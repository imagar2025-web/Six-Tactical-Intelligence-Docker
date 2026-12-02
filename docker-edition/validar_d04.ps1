param([Parameter(Mandatory=$true)][string]$R01, [Parameter(Mandatory=$true)][string]$R02, [switch]$OmitirCompilacion, [string]$Proyecto = "six-d042-validacion")
$ErrorActionPreference = 'Stop'
if ($Proyecto -notmatch '^[a-z0-9][a-z0-9_-]*$') { throw 'Nombre de proyecto Docker inválido.' }
$proyectoAnterior = $env:COMPOSE_PROJECT_NAME
$esperaAnterior = $env:ESPERA_ERROR
$intentosAnteriores = $env:MAX_INTENTOS
$env:MAX_INTENTOS = "3"
$env:ESPERA_ERROR = "2"
if ($Proyecto -notmatch '^[a-z0-9][a-z0-9_-]*$') { throw 'Nombre de proyecto Docker inválido.' }
$env:COMPOSE_PROJECT_NAME = $Proyecto
$nombreVolumen = "${Proyecto}_datos"
function Comprobar { if ($LASTEXITCODE -ne 0) { throw "Comando Docker falló con código $LASTEXITCODE" } }
try {
    $volumenes = @(docker volume ls --format '{{.Name}}')
    Comprobar
    if ($volumenes -contains $nombreVolumen) { throw 'El volumen de prueba ya existe. Revisar su contenido antes de iniciar una prueba nueva.' }
    $hash1 = (Get-FileHash -Algorithm SHA256 -LiteralPath $R01).Hash.ToLowerInvariant()
    $hash2 = (Get-FileHash -Algorithm SHA256 -LiteralPath $R02).Hash.ToLowerInvariant()
    if ($hash1 -eq $hash2) { throw 'R01 y R02 deben tener contenidos distintos.' }
    if (-not $OmitirCompilacion) { docker compose build ingestion; Comprobar }
    docker compose up -d --no-build ingestion; Comprobar
    Start-Sleep -Seconds 3
    $estado = docker compose ps --status running -q ingestion; Comprobar
    if (-not $estado) { throw 'El servicio no permanece activo; consultar docker compose logs ingestion.' }
    docker compose exec -T ingestion python -c "from pathlib import Path; p=Path('/opt/six/data/landing/rec/incompleto.tmp'); p.parent.mkdir(parents=True,exist_ok=True); p.write_bytes(b'parcial')"; Comprobar
    & ./publicar_rec.ps1 -Ruta $R01 -Nombre 'r01.rec'
    docker compose exec -T ingestion python -c "from pathlib import Path; import os; p=Path('/opt/six/data/ingesta/temporal-invalido'); p.write_bytes(b'REC invalido'); os.link(p, '/opt/six/data/landing/rec/invalido.rec'); p.unlink()"; Comprobar
    docker compose exec -T ingestion python /opt/six/servicio/esperar_error.py; Comprobar
    & ./publicar_rec.ps1 -Ruta $R01 -Nombre 'copia-r01.rec'
    & ./publicar_rec.ps1 -Ruta $R02 -Nombre 'r02.rec'
    docker compose exec -T ingestion python /opt/six/servicio/verificar_integracion.py inicial $hash1 $hash2; Comprobar
    docker compose restart ingestion; Comprobar
    docker compose exec -T ingestion python /opt/six/servicio/verificar_integracion.py reinicio $hash1 $hash2; Comprobar
    docker compose exec -T ingestion python /opt/six/servicio/verificar_integracion.py recuperar $hash1 $hash2; Comprobar
    docker compose exec -T ingestion python /opt/six/servicio/verificar_integracion.py recuperado $hash1 $hash2; Comprobar
    docker compose logs ingestion; Comprobar
    Write-Output "Volumen de prueba conservado: $nombreVolumen"
} finally { $env:COMPOSE_PROJECT_NAME = $proyectoAnterior; $env:ESPERA_ERROR = $esperaAnterior; $env:MAX_INTENTOS = $intentosAnteriores }
