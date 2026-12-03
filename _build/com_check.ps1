$path = (Get-ChildItem 'C:\Users\Sergey\Desktop\*.pptx' | Select-Object -First 1).FullName
$p = New-Object -ComObject PowerPoint.Application
$p.Visible = 0
try {
  $pres = $p.Presentations.Open($path, $true, $false, $false)
  Write-Output ('Opened slides: ' + $pres.Slides.Count)
  $pres.Close()
} catch {
  Write-Output ('ERROR: ' + $_.Exception.Message)
} finally {
  $p.Quit()
}
