param(
    [Parameter(Mandatory=$true)][string]$Ruta,
    [Parameter(Mandatory=$true)][string]$Nombre
)
$ErrorActionPreference = 'Stop'
if ([IO.Path]::GetFileName($Nombre) -ne $Nombre -or -not $Nombre.EndsWith('.rec', [StringComparison]::OrdinalIgnoreCase)) { throw 'El nombre debe ser un nombre de archivo REC simple.' }
$origen = (Resolve-Path -LiteralPath $Ruta).Path
$hashOrigen = (Get-FileHash -LiteralPath $origen -Algorithm SHA256).Hash.ToLowerInvariant()
$nombreCodificado = [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($Nombre))
$inicio = [System.Diagnostics.ProcessStartInfo]::new()
$inicio.FileName = (Get-Command docker -ErrorAction Stop).Source
$inicio.Arguments = "compose exec -T ingestion python /opt/six/servicio/cargar_rec.py $nombreCodificado $hashOrigen"
$inicio.UseShellExecute = $false
$inicio.RedirectStandardInput = $true
$proceso = [System.Diagnostics.Process]::Start($inicio)
try {
    $archivo = [IO.File]::OpenRead($origen)
    try { $archivo.CopyTo($proceso.StandardInput.BaseStream) } finally { $archivo.Dispose(); $proceso.StandardInput.Close() }
    $proceso.WaitForExit()
    if ($proceso.ExitCode -ne 0) { throw "Falló la publicación del REC (código $($proceso.ExitCode))." }
} finally { $proceso.Dispose() }
