Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing

$scriptPath = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $scriptPath

# Function to check if Ollama is installed
function Test-OllamaInstalled {
    try {
        $result = & ollama --version 2>&1
        if ($LASTEXITCODE -eq 0) {
            return $true
        }
        return $false
    } catch {
        return $false
    }
}

# Function to check if deepseek-r1:1.5b model is installed
function Test-DeepseekModelInstalled {
    try {
        $result = & ollama list 2>&1
        if ($result -match "deepseek-r1:1.5b") {
            return $true
        }
        return $false
    } catch {
        return $false
    }
}

# Check what is installed
$hasOllama = Test-OllamaInstalled
$hasDeepseek = Test-DeepseekModelInstalled

# Create uninstall form
$form = New-Object System.Windows.Forms.Form
$form.Text = "Uninstall Calculator"
$form.Size = New-Object System.Drawing.Size(400, 300)
$form.StartPosition = "CenterScreen"
$form.FormBorderStyle = "FixedDialog"
$form.MaximizeBox = $false
$form.MinimizeBox = $false

# Title label
$label = New-Object System.Windows.Forms.Label
$label.Location = New-Object System.Drawing.Point(20, 20)
$label.Size = New-Object System.Drawing.Size(360, 40)
$label.Text = "Select components to uninstall:"
$label.Font = New-Object System.Drawing.Font("Microsoft YaHei", 12, [System.Drawing.FontStyle]::Bold)
$form.Controls.Add($label)

# Main program checkbox (always shown)
$chkMain = New-Object System.Windows.Forms.CheckBox
$chkMain.Location = New-Object System.Drawing.Point(20, 70)
$chkMain.Size = New-Object System.Drawing.Size(360, 24)
$chkMain.Text = "Delete main program (main.exe and _internal folder)"
$chkMain.Font = New-Object System.Drawing.Font("Microsoft YaHei", 10)
$chkMain.Checked = $false
$form.Controls.Add($chkMain)

# Ollama checkbox (shown only if Ollama is installed)
$chkOllama = $null
if ($hasOllama) {
    $chkOllama = New-Object System.Windows.Forms.CheckBox
    $chkOllama.Location = New-Object System.Drawing.Point(20, 100)
    $chkOllama.Size = New-Object System.Drawing.Size(360, 24)
    $chkOllama.Text = "Uninstall Ollama"
    $chkOllama.Font = New-Object System.Drawing.Font("Microsoft YaHei", 10)
    $chkOllama.Checked = $false
    $form.Controls.Add($chkOllama)
}

# Deepseek model checkbox (shown only if model is installed)
$chkDeepseek = $null
if ($hasDeepseek) {
    $chkDeepseek = New-Object System.Windows.Forms.CheckBox
    $chkDeepseek.Location = New-Object System.Drawing.Point(20, 130)
    $chkDeepseek.Size = New-Object System.Drawing.Size(360, 24)
    $chkDeepseek.Text = "Uninstall deepseek-r1:1.5b model"
    $chkDeepseek.Font = New-Object System.Drawing.Font("Microsoft YaHei", 10)
    $chkDeepseek.Checked = $false
    $form.Controls.Add($chkDeepseek)
}

# OK button
$btnOK = New-Object System.Windows.Forms.Button
$btnOK.Location = New-Object System.Drawing.Point(100, 200)
$btnOK.Size = New-Object System.Drawing.Size(100, 30)
$btnOK.Text = "OK"
$btnOK.DialogResult = "OK"
$btnOK.Font = New-Object System.Drawing.Font("Microsoft YaHei", 10)
$form.Controls.Add($btnOK)

# Cancel button
$btnCancel = New-Object System.Windows.Forms.Button
$btnCancel.Location = New-Object System.Drawing.Point(220, 200)
$btnCancel.Size = New-Object System.Drawing.Size(100, 30)
$btnCancel.Text = "Cancel"
$btnCancel.DialogResult = "Cancel"
$btnCancel.Font = New-Object System.Drawing.Font("Microsoft YaHei", 10)
$form.Controls.Add($btnCancel)

# Show form
$result = $form.ShowDialog()

if ($result -ne "OK") {
    [System.Windows.Forms.MessageBox]::Show("Uninstall cancelled", "Uninstall Calculator", "OK", "Information")
    exit 0
}

# Check if at least one option is selected
$selected = $false
if ($chkMain.Checked) { $selected = $true }
if ($chkOllama -and $chkOllama.Checked) { $selected = $true }
if ($chkDeepseek -and $chkDeepseek.Checked) { $selected = $true }

if (-not $selected) {
    [System.Windows.Forms.MessageBox]::Show("Please select at least one option", "Uninstall Calculator", "OK", "Warning")
    exit 0
}

# Perform uninstall based on user selection
if ($chkDeepseek -and $chkDeepseek.Checked) {
    Write-Host "Uninstalling deepseek-r1:1.5b model..."
    Start-Process -FilePath "cmd.exe" -ArgumentList "/c", "ollama rm deepseek-r1:1.5b" -Wait -NoNewWindow
    Write-Host "Model uninstall completed"
}

if ($chkOllama -and $chkOllama.Checked) {
    Write-Host "`nUninstalling Ollama..."
    $uninsPath = Join-Path $scriptPath "ollama\unins000.exe"
    if (Test-Path $uninsPath) {
        Start-Process -FilePath $uninsPath -Wait
        Write-Host "Ollama uninstalled successfully"
    } else {
        Write-Host "Ollama uninstall program not found, trying to stop processes and delete directory..."
        
        # Stop Ollama service before deleting
        try {
            Stop-Service -Name "ollama" -Force -ErrorAction SilentlyContinue
            Write-Host "Stopped Ollama service"
        } catch {
            Write-Host "Failed to stop Ollama service"
        }
        
        # Kill Ollama processes
        try {
            Get-Process | Where-Object {$_.ProcessName -like "*ollama*"} | Stop-Process -Force -ErrorAction SilentlyContinue
            Write-Host "Killed Ollama processes"
        } catch {
            Write-Host "Failed to kill Ollama processes"
        }
        
        # Wait for processes to terminate
        Start-Sleep -Seconds 2
        
        # Delete ollama directory
        $ollamaDir = Join-Path $scriptPath "ollama"
        if (Test-Path $ollamaDir) {
            Remove-Item $ollamaDir -Recurse -Force -ErrorAction SilentlyContinue
            Write-Host "Deleted ollama directory"
        }
    }
}

if ($chkMain.Checked) {
    Write-Host "`nDeleting main program files..."
    
    # Delete main.exe
    $mainExe = Join-Path $scriptPath "main.exe"
    if (Test-Path $mainExe) {
        Remove-Item $mainExe -Force
        Write-Host "Deleted main.exe"
    }
    
    # Delete _internal folder
    $internalDir = Join-Path $scriptPath "_internal"
    if (Test-Path $internalDir) {
        Remove-Item $internalDir -Recurse -Force
        Write-Host "Deleted _internal folder"
    }
    
    # Delete uninstall scripts
    $uninstallBat = Join-Path $scriptPath "uninstall.bat"
    if (Test-Path $uninstallBat) {
        Remove-Item $uninstallBat -Force
    }
    
    $uninstallPs1 = Join-Path $scriptPath "uninstall.ps1"
    if (Test-Path $uninstallPs1) {
        Remove-Item $uninstallPs1 -Force
    }
}

Write-Host "`nUninstall completed!"
[System.Windows.Forms.MessageBox]::Show("Uninstall completed!", "Uninstall Calculator", "OK", "Information")
