# Report the page each heading, figure caption and table caption lands on.
#
#   powershell -File docs/report/pagenumbers.ps1
#
# docs/report/pages.json holds the numbers the contents and the lists of
# figures and tables print. They are measured rather than estimated, which
# means they go stale when the content changes. Rebuild the .docx, run this,
# and paste the result back into pages.json.
#
# Word reports an absolute page number, so the body figures have the front
# matter's page count subtracted to give the printed, restarted number.
# Needs Word; LibreOffice has no equivalent of ComputeStatistics here.

$base = Join-Path $PSScriptRoot 'BCSE497J_Project_I_Report_Project_Vitruvian.docx'
if (-not (Test-Path $base)) { throw "build the report first: node docs/report/build.cjs" }

$w = New-Object -ComObject Word.Application
$w.Visible = $false
$d = $w.Documents.Open($base, $false, $true)
$w.ActiveWindow.View.Type = 3   # print layout, so pagination is real
$d.Repaginate()

# The front matter is its own section; its length is the offset to subtract.
$frontPages = $d.Sections.Item(1).Range.Information(4)

foreach ($para in $d.Paragraphs) {
  $t = $para.Range.Text.Trim()
  if ($t.Length -eq 0) { continue }
  if ($t -notmatch '^(CHAPTER \d|APPENDIX|Figure \d|Table \d|\d+(\.\d+)+ \S)') { continue }
  $abs = $para.Range.Information(3)
  $printed = if ($abs -gt $frontPages) { $abs - $frontPages } else { $abs }
  "{0}`t{1}" -f $printed, $t
}

$d.Close(0)
$w.Quit()
