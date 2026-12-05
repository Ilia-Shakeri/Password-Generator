param(
    [string]$Archive = (Join-Path $PSScriptRoot '..\dist\Password-Generator-Windows-x64.zip'),
    [string]$Executable,
    [string]$ExpectedVersion
)

$ErrorActionPreference = 'Stop'
if (!$Executable) {
    $zip = (Resolve-Path -LiteralPath $Archive).Path
    $checksumFile = "$zip.sha256"
    $expectedHash = (Get-Content -LiteralPath $checksumFile -TotalCount 1) -split '\s+' | Select-Object -First 1
    if ((Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash -ne $expectedHash) {
        throw 'The bundle checksum does not match.'
    }
}

$parent = (New-Item -ItemType Directory -Path (Join-Path $PSScriptRoot '..\build') -Force).FullName
$testFolder = Join-Path $parent ('win-' + [Guid]::NewGuid().ToString('N').Substring(0, 12))
New-Item -ItemType Directory -Path $testFolder | Out-Null
$process = $null
$gui = $null
try {
    $binary = Join-Path $testFolder 'Password Generator.exe'
    $localData = Join-Path $testFolder 'data'
    $app = Join-Path $testFolder 'Password Generator'
    $launches = @('ZIP')
    if ($Executable) {
        Copy-Item -LiteralPath $Executable -Destination $binary
        $launches = @('First launch', 'Cached launch')
    } else {
        Expand-Archive -LiteralPath $zip -DestinationPath $testFolder
        $binary = Join-Path $app 'Password Generator.exe'
    }

    if ($ExpectedVersion) {
        $info = (Get-Item -LiteralPath $binary).VersionInfo
        if ($info.ProductName -ne 'Password Generator' -or $info.ProductVersion -ne $ExpectedVersion -or
            $info.FileVersion -ne $ExpectedVersion) {
            throw "The launcher needs the Password Generator name and version $ExpectedVersion."
        }
    }

    $launch = New-Object System.Diagnostics.ProcessStartInfo
    $launch.FileName = $binary
    $launch.WorkingDirectory = $testFolder
    $launch.UseShellExecute = $false
    $launch.EnvironmentVariables['PATH'] = "$env:SystemRoot\System32;$env:SystemRoot"
    $launch.EnvironmentVariables['LOCALAPPDATA'] = $localData
    $cachedPath = $null
    foreach ($attempt in $launches) {
        $gui = $null
        $timer = [System.Diagnostics.Stopwatch]::StartNew()
        $process = [System.Diagnostics.Process]::Start($launch)
        do {
            Start-Sleep -Milliseconds 100
            if ($null -eq $gui) {
                $gui = Get-Process -Name pythonw -ErrorAction SilentlyContinue | Where-Object {
                    $_.Path -and $_.Path.StartsWith($testFolder + '\', [StringComparison]::OrdinalIgnoreCase) -and
                        $_.Path.EndsWith('\Password Generator\_internal\pythonw.exe', [StringComparison]::OrdinalIgnoreCase)
                } | Select-Object -First 1
            }
            if ($null -ne $gui) {
                $gui.Refresh()
            }
            $open = $null -ne $gui -and !$gui.HasExited -and $gui.MainWindowTitle -eq 'Password Generator'
        } until ($process.HasExited -or $open -or $timer.Elapsed.TotalSeconds -ge 45)
        if (!$open) {
            throw 'The executable did not open the app window.'
        }
        Write-Output "$attempt opened Password Generator.exe in $($timer.ElapsedMilliseconds) ms."
        $runtime = Split-Path -Parent $gui.Path
        $app = Split-Path -Parent $runtime
        $packageLogo = Join-Path $runtime 'app/password_generator/assets/logo.png'
        $releaseLogo = Join-Path $runtime 'app/assets/logo.png'
        $hasLogo = (Test-Path -LiteralPath $packageLogo -PathType Leaf) -or
                   (Test-Path -LiteralPath $releaseLogo -PathType Leaf)
        if (!(Test-Path -LiteralPath (Join-Path $app 'Third Party Notices.txt') -PathType Leaf) -or
            (($Executable -or $ExpectedVersion) -and !$hasLogo) -or
            !(Get-ChildItem -LiteralPath $runtime -Filter 'Qt6Core.dll' -Recurse) -or
            !(Get-ChildItem -LiteralPath $runtime -Filter 'python3*.dll')) {
            throw 'The bundle is missing the runtime, icon, or notices.'
        }
        if ($cachedPath -and ($app -ne $cachedPath -or (Get-Item -LiteralPath $app).CreationTimeUtc -ne $created)) {
            throw 'The second launch did not reuse the extracted bundle.'
        }
        $cachedPath = $app
        $created = (Get-Item -LiteralPath $app).CreationTimeUtc
        if (!$gui.CloseMainWindow() -or !$process.WaitForExit(5000) -or $process.ExitCode -ne 0) {
            throw 'The bundled app did not close cleanly.'
        }
    }
} finally {
    if ($null -ne $gui -and !$gui.HasExited) {
        $gui.Kill()
        $null = $gui.WaitForExit(5000)
    }
    if ($null -ne $process -and !$process.HasExited) {
        $process.Kill()
        $null = $process.WaitForExit(5000)
    }
    $resolved = (Resolve-Path -LiteralPath $testFolder).Path
    if (!$resolved.StartsWith($parent + [IO.Path]::DirectorySeparatorChar, [StringComparison]::OrdinalIgnoreCase)) {
        throw 'The test folder leaves the build folder.'
    }
    for ($attempt = 1; $attempt -le 20; $attempt++) {
        try {
            Remove-Item -LiteralPath $resolved -Recurse -Force
            break
        } catch [System.UnauthorizedAccessException], [System.IO.IOException] {
            if ($attempt -eq 20) {
                throw
            }
            Start-Sleep -Milliseconds 500
        }
    }
}
