# PowerShell script to replace text-white with text-gray-600, excluding dark mode styles

$templatesDir = "c:\Users\Acer\Desktop\new\bim_resource_share\templates"
$changedFiles = @()
$totalChanges = 0

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "Replacing text-white with text-gray-600" -ForegroundColor Cyan
Write-Host "Excluding dark mode styles (dark:text-white)" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host ""

# Get all HTML files recursively
$htmlFiles = Get-ChildItem -Path $templatesDir -Filter "*.html" -Recurse

foreach ($file in $htmlFiles) {
    $content = Get-Content -Path $file.FullName -Raw -Encoding UTF8
    $originalContent = $content
    $fileChanges = 0
    
    # Replace text-white with text-gray-600, but not when preceded by dark:
    # We'll use a regex that matches text-white not preceded by dark:
    $pattern = '(?<!dark:)text-white\b'
    $replacement = 'text-gray-600'
    
    # Count matches before replacement
    $matches = [regex]::Matches($content, $pattern)
    $fileChanges = $matches.Count
    
    if ($fileChanges -gt 0) {
        # Perform replacement
        $content = [regex]::Replace($content, $pattern, $replacement)
        
        # Write back to file
        [System.IO.File]::WriteAllText($file.FullName, $content, [System.Text.Encoding]::UTF8)
        
        $relativePath = $file.FullName.Replace($templatesDir + "\", "")
        Write-Host "✓ $relativePath ($fileChanges changes)" -ForegroundColor Green
        
        $changedFiles += $file.FullName
        $totalChanges += $fileChanges
    }
}

Write-Host ""
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "✓ Complete!" -ForegroundColor Green
Write-Host "  Files updated: $($changedFiles.Count)" -ForegroundColor Yellow
Write-Host "  Total changes: $totalChanges" -ForegroundColor Yellow
Write-Host "============================================================" -ForegroundColor Cyan
