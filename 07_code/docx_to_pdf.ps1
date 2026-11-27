# Exports a .docx to PDF with Microsoft Word so the PDF matches the Word layout exactly; prints the page count.
# Usage: powershell -File code/docx_to_pdf.ps1 <in.docx> <out.pdf>
param([string]$In, [string]$Out)
$w = New-Object -ComObject Word.Application
$w.Visible = $false; $w.DisplayAlerts = 0
try {
    $d = $w.Documents.Open((Resolve-Path $In).Path, $false, $true, $false)
    "pages: " + $d.ComputeStatistics(2)
    $d.ExportAsFixedFormat($Out, 17)   # 17 = wdExportFormatPDF
    $d.Close(0)
} finally {
    $w.Quit()
    [void][Runtime.InteropServices.Marshal]::ReleaseComObject($w)
}
