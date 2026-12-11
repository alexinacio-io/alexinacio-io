$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$temp = [System.IO.Path]::GetTempFileName()
try {
    Invoke-WebRequest -Uri 'https://netsystecnologia.com.br/logo_site.png' -OutFile $temp -UseBasicParsing
    $bytes = [System.IO.File]::ReadAllBytes($temp)
    if ($bytes.Length -lt 24 -or [BitConverter]::ToString($bytes,0,8) -ne '89-50-4E-47-0D-0A-1A-0A') { throw 'Expected the original PNG from the Netsys website.' }
    $b64 = [Convert]::ToBase64String($bytes)
    $markup = '<g id="netsys-official-logo"><rect x="48" y="36" width="300" height="78" rx="12" fill="#f1f5f9" fill-opacity=".97"/><image x="61" y="43" width="274" height="64" preserveAspectRatio="xMidYMid meet" xmlns:xlink="http://www.w3.org/1999/xlink" xlink:href="data:image/png;base64,' + $b64 + '"/></g>'
    $updates = @{}
    foreach ($relative in @('assets/footer.svg','assets/static/footer.svg')) {
        $file = Join-Path $root $relative
        $svg = [System.IO.File]::ReadAllText($file)
        if ($svg.Contains('id="netsys-official-logo"')) { continue }
        if (-not $svg.Contains('Design. Build. Secure. Scale.') -or -not $svg.Contains('<text x="500"')) { throw "Unexpected footer format: $relative" }
        $svg = $svg.Replace('<text x="500"','<text x="655"').Replace('</svg>', $markup + '</svg>')
        [xml]$validated = $svg
        $updates[$file] = $svg
    }
    foreach ($file in $updates.Keys) { [System.IO.File]::WriteAllText($file,$updates[$file],(New-Object System.Text.UTF8Encoding($false))) }
    Write-Host 'Original Netsys logo embedded in both footer variants.'
} finally { Remove-Item $temp -Force -ErrorAction SilentlyContinue }
