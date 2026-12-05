param(
    [string]$Archive = (Join-Path $PSScriptRoot '..\dist\Password-Generator-Windows-x64.zip'),
    [switch]$RequireSignature,
    [string]$ExpectedVersion
)

$ErrorActionPreference = 'Stop'
$zip = (Resolve-Path -LiteralPath $Archive).Path
$checksumFile = "$zip.sha256"
$expectedHash = (Get-Content -LiteralPath $checksumFile -TotalCount 1) -split '\s+' | Select-Object -First 1
if ((Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash -ne $expectedHash) {
    throw 'The bundle checksum does not match.'
}

$parent = (New-Item -ItemType Directory -Path (Join-Path $PSScriptRoot '..\build') -Force).FullName
$testFolder = Join-Path $parent ('bundle-test-' + [Guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $testFolder | Out-Null
$process = $null
$gui = $null
try {
    Expand-Archive -LiteralPath $zip -DestinationPath $testFolder
    $app = Join-Path $testFolder 'Password Generator'
    $binary = Join-Path $app 'Password Generator.exe'
    $runtime = Join-Path $app '_internal'
    $interpreter = Join-Path $runtime 'pythonw.exe'
    if (!(Test-Path -LiteralPath $binary -PathType Leaf) -or
        !(Test-Path -LiteralPath (Join-Path $app 'Third Party Notices.txt') -PathType Leaf) -or
        !(Get-ChildItem -LiteralPath $runtime -Filter 'Qt6Core.dll' -Recurse) -or
        !(Get-ChildItem -LiteralPath $runtime -Filter 'python3*.dll')) {
        throw 'The ZIP is missing the executable, runtime, or notices.'
    }

    $signature = Get-AuthenticodeSignature -LiteralPath $binary
    Write-Output "Launcher signature: $($signature.Status)."
    if ($signature.Status -eq 'Valid') {
        Write-Output "Launcher publisher: $($signature.SignerCertificate.Subject)."
    }
    if ($RequireSignature -and ($signature.Status -ne 'Valid' -or
        $signature.SignatureType -ne 'Authenticode' -or !$signature.TimeStamperCertificate)) {
        throw 'The launcher needs a trusted, timestamped Authenticode signature.'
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
    $timer = [System.Diagnostics.Stopwatch]::StartNew()
    $process = [System.Diagnostics.Process]::Start($launch)
    do {
        Start-Sleep -Milliseconds 100
        if ($null -eq $gui) {
            $gui = Get-Process -Name pythonw -ErrorAction SilentlyContinue |
                Where-Object Path -EQ $interpreter | Select-Object -First 1
        }
        if ($null -ne $gui) {
            $gui.Refresh()
        }
        $open = $null -ne $gui -and !$gui.HasExited -and $gui.MainWindowTitle -eq 'Password Generator'
    } until ($process.HasExited -or $open -or $timer.Elapsed.TotalSeconds -ge 20)
    if (!$open) {
        throw 'The bundled executable did not open the app window.'
    }
    Write-Output "Password Generator.exe opened in $($timer.ElapsedMilliseconds) ms."
    if (!$gui.CloseMainWindow() -or !$process.WaitForExit(5000) -or $process.ExitCode -ne 0) {
        throw 'The bundled app did not close cleanly.'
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
