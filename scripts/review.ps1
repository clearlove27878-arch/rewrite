$ErrorActionPreference='Stop'
$configs=@('.config\rewrite\python.txt','.config\zh-writing-review\python.txt')
$candidates=@($env:REWRITE_PYTHON,$env:ZH_WRITING_PYTHON,(Join-Path $PSScriptRoot '..\.venv\Scripts\python.exe'))
foreach ($relative in $configs) {
  $cfg=Join-Path $HOME $relative
  if (Test-Path -LiteralPath $cfg -PathType Leaf) {$candidates+=((Get-Content -LiteralPath $cfg -Raw -Encoding UTF8).Trim())}
}
$runner=$candidates|Where-Object {$_ -and (Test-Path -LiteralPath $_ -PathType Leaf)}|Select-Object -First 1
if (!$runner){$runner=(Get-Command python -CommandType Application -ErrorAction Stop|Select-Object -First 1).Source}
$command='review.py'
$rest=@($args)
if ($rest.Count -gt 0) {
  $special=@{'--cycle'='cycle.py';'--check'='check.py';'--restore'='restore37.py'}
  if($special.ContainsKey([string]$rest[0])) {
    $command=$special[[string]$rest[0]]
    $rest=@($rest|Select-Object -Skip 1)
  }
}
& $runner -B -X utf8 (Join-Path $PSScriptRoot $command) @rest
if ($LASTEXITCODE -ne 0){throw "写作审读未完成，退出码 $LASTEXITCODE。"}
