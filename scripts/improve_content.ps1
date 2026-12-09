# Improves the 90-day course content with the AI, using the free Groq quota (slow: run it overnight, it can be stopped and run again).
#   1. lengthen_options.py   wrong multiple-choice options that make the right answer easy to guess (longest option)
#   2. enrich_explanations.py   one-line explanations that do not explain
# The two must not run at the same time (they edit the same files), so this runs them one after the other.
#
#   powershell -ExecutionPolicy Bypass -File scripts/improve_content.ps1
#   then:  python scripts/validate_content.py   (warnings list what is still left)

$root = Resolve-Path "$PSScriptRoot\.."
Set-Location $root
$py = "C:\Users\User\AppData\Local\Python\bin\python.exe"
& $py -u scripts\lengthen_options.py --all
& $py -u scripts\enrich_explanations.py --all
& $py scripts\validate_content.py | Select-String "warn|TOTAL"
