$gatewayUrl = "http://127.0.0.1:8791/?token=claw2026abc456def789ghi012jkl345";

$shortcutPath = [System.IO.Path]::Combine($env:USERPROFILE, "Desktop", "OpenClaw.lnk");
$wsh = New-Object -ComObject WScript.Shell;
$shortcut = $wsh.CreateShortcut($shortcutPath);
$shortcut.TargetPath = "msedge.exe";
$shortcut.Arguments = $gatewayUrl;
$shortcut.WorkingDirectory = "C:\Program Files (x86)\Microsoft\Edge\Application";
$shortcut.Save();

[System.Runtime.Interopservices.Marshal]::ReleaseComObject($wsh) | Out-Null;

Write-Host "Created shortcut: $shortcutPath" -ForegroundColor Green;
Write-Host "Target: $gatewayUrl" -ForegroundColor Cyan;

$desktop = [System.IO.Path]::Combine($env:USERPROFILE, "Desktop");
$openClawShortcut = [System.IO.Path]::Combine($desktop, "OpenClaw.lnk");

if (Test-Path $openClawShortcut) {
    Write-Host "Double-click the shortcut on your desktop to open OpenClaw!" -ForegroundColor Yellow;
} else {
    Write-Host "Shortcut could not be created. Please open manually." -ForegroundColor Red;
}
