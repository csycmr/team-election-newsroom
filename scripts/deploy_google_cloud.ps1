# First deployment only. Run ONLY after approval of resources, costs and data import.
# Uses existing gcloud login; local recovery credentials are Windows-user encrypted.
param(
    [string]$Gcloud = 'gcloud',
    [string]$Python = '.\.venv\Scripts\python.exe',
    [Security.SecureString]$EditorPassword
)
$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
$newsroomProject = 'seoul-election-live-517000'
$newsroomRegion = 'us-central1'
$newsroomRuntime = "newsroom-run@$newsroomProject.iam.gserviceaccount.com"
$newsroomBuilder = "newsroom-build@$newsroomProject.iam.gserviceaccount.com"
$newsroomRevision = git rev-parse --short HEAD
if ($LASTEXITCODE -ne 0) { throw 'Cannot identify deployment revision' }
$newsroomImage = "$newsroomRegion-docker.pkg.dev/$newsroomProject/newsroom/web:$newsroomRevision"

function Invoke-NewsroomGcloud {
    & $Gcloud @args "--project=$newsroomProject" --quiet
    if ($LASTEXITCODE -ne 0) { throw 'Google Cloud command failed; stop before continuing' }
}

# Confirm exactly the approved LOCAL dataset before any cloud change.
& $Python -c "from pathlib import Path; from scripts.migrate_sqlite_to_firestore import read_snapshot; s=read_snapshot(Path('data/processed/election_newsroom.db')); assert (len(s['articles']),len(s['audit_logs'])) == (6,10), 'Local data changed; review before deploying'"
if ($LASTEXITCODE -ne 0) { throw 'Local import source check failed' }

# Optional caller-supplied password: -EditorPassword (Read-Host -AsSecureString).
# Otherwise generate it and immediately retain a DPAPI-encrypted recovery copy.
# Export-Clixml SecureStrings can only be decrypted by this Windows user/machine.
if (-not $IsWindows) { throw 'Credential recovery requires Windows DPAPI' }
New-Item -ItemType Directory -Force exports | Out-Null
$newsroomRecoveryPath = Join-Path (Get-Location) 'exports/newsroom-credentials.clixml'
if (Test-Path -LiteralPath $newsroomRecoveryPath) {
    if ($EditorPassword) { throw 'Recovery credentials already exist; do not overwrite them' }
    $newsroomCredentials = Import-Clixml -LiteralPath $newsroomRecoveryPath
} else {
    if (-not $EditorPassword) {
        $EditorPassword = ConvertTo-SecureString ([Convert]::ToHexString([Security.Cryptography.RandomNumberGenerator]::GetBytes(24))) -AsPlainText -Force
    }
    $newsroomCredentials = [pscustomobject]@{
        EditorPassword = $EditorPassword
        NewsroomWriteToken = ConvertTo-SecureString ([Convert]::ToHexString([Security.Cryptography.RandomNumberGenerator]::GetBytes(32))) -AsPlainText -Force
    }
    $newsroomCredentials | Export-Clixml -LiteralPath $newsroomRecoveryPath
}
$newsroomCredentials = Import-Clixml -LiteralPath $newsroomRecoveryPath
if (-not [PSCredential]::new('editor', $newsroomCredentials.EditorPassword).GetNetworkCredential().Password) {
    throw 'Encrypted editor password cannot be recovered by this Windows user'
}
Write-Host "Credentials retained with Windows user encryption: $newsroomRecoveryPath"

Invoke-NewsroomGcloud services enable run.googleapis.com firestore.googleapis.com cloudbuild.googleapis.com artifactregistry.googleapis.com secretmanager.googleapis.com iam.googleapis.com cloudresourcemanager.googleapis.com
$newsroomDatabases = Invoke-NewsroomGcloud firestore databases list --format=json | ConvertFrom-Json
$newsroomDefault = $newsroomDatabases | Where-Object { $_.name.EndsWith('/databases/(default)') }
if ($newsroomDefault) {
    if ($newsroomDefault.type -ne 'FIRESTORE_NATIVE' -or $newsroomDefault.locationId -ne $newsroomRegion) {
        throw 'Existing default database differs from the approved Native/us-central1 configuration'
    }
} else {
    Invoke-NewsroomGcloud firestore databases create '--database=(default)' "--location=$newsroomRegion" --type=firestore-native --edition=standard
}
Invoke-NewsroomGcloud artifacts repositories create newsroom --repository-format=docker "--location=$newsroomRegion"
Invoke-NewsroomGcloud iam service-accounts create newsroom-run
Invoke-NewsroomGcloud iam service-accounts create newsroom-build
Invoke-NewsroomGcloud projects add-iam-policy-binding $newsroomProject "--member=serviceAccount:$newsroomRuntime" --role=roles/datastore.user
Invoke-NewsroomGcloud projects add-iam-policy-binding $newsroomProject "--member=serviceAccount:$newsroomBuilder" --role=roles/cloudbuild.builds.builder

# Secret values travel via stdin, never command arguments or Git.
$newsroomSecretsCode = @'
import json, subprocess, sys
from app.config import Settings
s = Settings()
provided = json.load(sys.stdin)
values = {
    "newsroom-write-token": provided["write_token"],
    "newsroom-editor-password": provided["editor_password"],
    "newsroom-openai-api-key": s.openai_api_key,
}
if not values["newsroom-openai-api-key"]:
    raise SystemExit("OPENAI_API_KEY is missing; stop and review AI configuration")
for name, value in values.items():
    subprocess.run([sys.argv[1], "secrets", "create", name,
        "--project=seoul-election-live-517000", "--replication-policy=user-managed",
        "--locations=us-central1", "--data-file=-", "--quiet"],
        input=value.encode("utf-8"), check=True)
'@
$newsroomSecretInput = @{
    write_token = [PSCredential]::new('newsroom', $newsroomCredentials.NewsroomWriteToken).GetNetworkCredential().Password
    editor_password = [PSCredential]::new('editor', $newsroomCredentials.EditorPassword).GetNetworkCredential().Password
} | ConvertTo-Json -Compress
try {
    $newsroomSecretInput | & $Python -c $newsroomSecretsCode $Gcloud
} finally {
    $newsroomSecretInput = $null
}
if ($LASTEXITCODE -ne 0) { throw 'Secret registration failed' }
foreach ($newsroomSecret in @('newsroom-write-token', 'newsroom-editor-password', 'newsroom-openai-api-key')) {
    Invoke-NewsroomGcloud secrets add-iam-policy-binding $newsroomSecret "--member=serviceAccount:$newsroomRuntime" --role=roles/secretmanager.secretAccessor
}

# Apply precisely the checked-in index configuration before importing documents.
$newsroomIndexes = Get-Content -Raw firestore.indexes.json | ConvertFrom-Json
foreach ($newsroomIndex in $newsroomIndexes.indexes) {
    $newsroomIndexArgs = @('firestore', 'indexes', 'composite', 'create', '--database=(default)', "--collection-group=$($newsroomIndex.collectionGroup)", '--query-scope=collection')
    foreach ($newsroomField in $newsroomIndex.fields) {
        $newsroomIndexArgs += "--field-config=field-path=$($newsroomField.fieldPath),order=$($newsroomField.order.ToLower())"
    }
    Invoke-NewsroomGcloud @newsroomIndexArgs
}
foreach ($newsroomOverride in $newsroomIndexes.fieldOverrides) {
    Invoke-NewsroomGcloud firestore indexes fields update $newsroomOverride.fieldPath '--database=(default)' "--collection-group=$($newsroomOverride.collectionGroup)" --disable-indexes
}

# One local SQLite snapshot import using the existing gcloud user's short-lived token.
$newsroomImportCode = @'
import json, subprocess, sys
from pathlib import Path
from google.cloud import firestore
from google.oauth2.credentials import Credentials
from scripts.migrate_sqlite_to_firestore import read_snapshot, import_snapshot
token = subprocess.check_output([sys.argv[1], "auth", "print-access-token",
    "--project=seoul-election-live-517000", "--quiet"], text=True).strip()
client = firestore.Client(project="seoul-election-live-517000", credentials=Credentials(token))
try:
    print(json.dumps(import_snapshot(read_snapshot(Path("data/processed/election_newsroom.db")), client)))
finally:
    client.close()
'@
& $Python -c $newsroomImportCode $Gcloud
if ($LASTEXITCODE -ne 0) { throw 'Local SQLite import failed' }

Invoke-NewsroomGcloud builds submit . "--tag=$newsroomImage" "--region=$newsroomRegion" --machine-type=e2-standard-2 "--service-account=projects/$newsroomProject/serviceAccounts/$newsroomBuilder" --default-buckets-behavior=regional-user-owned-bucket --ignore-file=.gcloudignore
New-Item -ItemType Directory -Force exports | Out-Null
(Get-Content -Raw cloud-run.yaml).Replace('IMAGE_URI', $newsroomImage) | Set-Content -Encoding utf8 exports/cloud-run.rendered.yaml
Invoke-NewsroomGcloud run services replace exports/cloud-run.rendered.yaml "--region=$newsroomRegion"
Invoke-NewsroomGcloud run services add-iam-policy-binding election-newsroom "--region=$newsroomRegion" --member=allUsers --role=roles/run.invoker
Invoke-NewsroomGcloud run services describe election-newsroom "--region=$newsroomRegion" '--format=value(status.url)'
