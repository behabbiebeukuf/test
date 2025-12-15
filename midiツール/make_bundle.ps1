param(
  [string]$Root = (Get-Location).Path,
  [ValidateSet("min","full")] [string]$Mode = "min",
  [int]$MaxKB = 500,
  [string]$Out = ""
)

# Output file default
if ([string]::IsNullOrWhiteSpace($Out)) {
  $Out = Join-Path $Root ("bundle_" + $Mode + ".md")
}

# Which extensions to include
$exts = @(".py",".bat",".cmd",".ps1",".json",".ini",".md",".txt")

# Ignore heavy / generated folders
$ignoreDirRegex = '(\\|/)(stems|__pycache__|\.venv|\.venv_v6|\.venv_v7|ffmpeg)(\\|/)'
$ignoreCacheRegex = '(\\|/)cache_[^\\/]+'  # stems/cache_xxx

# In min mode, only include key files (Geminiに投げやすい)
$minList = @(
  "README_FIRST_JP.md",
  "README_GUI_JP.md",
  "start_gui.bat",
  "setup_v6.bat",
  "sitecustomize.py",
  "gui.py",
  "v6\transcribe_v6.py",
  "v6\demucs_wrap.py",
  "v6\requirements.txt",
  "v6\README_V6_JP.md"
)

function Write-Block($path, $rel) {
  $ext = [IO.Path]::GetExtension($path).TrimStart('.')
  if ([string]::IsNullOrWhiteSpace($ext)) { $ext = "text" }

  "`n---`n## $rel`n" | Out-File $Out -Append -Encoding utf8
  "```$ext`n" | Out-File $Out -Append -Encoding utf8

  try {
    (Get-Content $path -Raw -ErrorAction Stop) | Out-File $Out -Append -Encoding utf8
  } catch {
    "# [SKIPPED] Could not read: $rel`n" | Out-File $Out -Append -Encoding utf8
  }

  "`n```" | Out-File $Out -Append -Encoding utf8
}

Remove-Item $Out -ErrorAction SilentlyContinue
"# Tool Bundle ($Mode)`n`nRoot: $Root`nMaxKB: $MaxKB`n" | Out-File $Out -Encoding utf8

if ($Mode -eq "min") {
  foreach ($rel in $minList) {
    $p = Join-Path $Root $rel
    if (Test-Path $p) {
      $sizeKB = [math]::Ceiling((Get-Item $p).Length / 1KB)
      if ($sizeKB -le $MaxKB) {
        Write-Block $p $rel
      } else {
        "`n---`n## $rel`n`n# [SKIPPED] Too large: ${sizeKB}KB > ${MaxKB}KB`n" | Out-File $Out -Append -Encoding utf8
      }
    }
  }
  Write-Host "Done: $Out"
  exit 0
}

# full mode
Get-ChildItem -Path $Root -Recurse -File -Force -ErrorAction SilentlyContinue |
  Where-Object {
    $f = $_
    $extOk = $exts -contains $f.Extension.ToLower()
    if (-not $extOk) { return $false }

    $full = $f.FullName
    if ($full -eq $Out) { return $false }
    if ($full -match $ignoreDirRegex) { return $false }
    if ($full -match $ignoreCacheRegex) { return $false }

    $sizeKB = [math]::Ceiling($f.Length / 1KB)
    if ($sizeKB -gt $MaxKB) { return $false }

    return $true
  } |
  Sort-Object FullName |
  ForEach-Object {
    $rel = $_.FullName.Substring($Root.Length).TrimStart('\','/')
    Write-Block $_.FullName $rel
  }

Write-Host "Done: $Out"
