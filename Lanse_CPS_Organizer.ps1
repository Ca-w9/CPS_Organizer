$ProjectDir = $PSScriptRoot
$GuiScript = Join-Path $ProjectDir "gui.py"

$PythonW = Get-Command pythonw -ErrorAction SilentlyContinue
if ($PythonW) {
    Start-Process -FilePath $PythonW.Source -ArgumentList "`"$GuiScript`"" -WorkingDirectory $ProjectDir
    exit 0
}

$PyW = Get-Command pyw -ErrorAction SilentlyContinue
if ($PyW) {
    Start-Process -FilePath $PyW.Source -ArgumentList "`"$GuiScript`"" -WorkingDirectory $ProjectDir
    exit 0
}

$Python = Get-Command python -ErrorAction SilentlyContinue
if ($Python) {
    Start-Process -FilePath $Python.Source -ArgumentList "`"$GuiScript`"" -WorkingDirectory $ProjectDir
    exit 0
}

Write-Host "Erè: Python pa jwenn sou òdinatè sa a. Tanpri enstale Python 3 epi eseye ankò." -ForegroundColor Red
Read-Host "Peze Enter pou fèmen"
