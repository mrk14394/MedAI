param(
    [string]$RepositoryRoot = (Split-Path -Parent $PSScriptRoot)
)

$ErrorActionPreference = 'Stop'
$generated = Join-Path $RepositoryRoot 'docs\clinical\gate1\generated'

if (-not (Test-Path -LiteralPath $generated)) {
    throw "Generated document directory does not exist: $generated"
}

$docxFiles = @(Get-ChildItem -LiteralPath $generated -Filter '*.docx' -File)
if ($docxFiles.Count -eq 0) {
    throw "No DOCX files found. Run tools/build_gate1_documents.py first."
}

$word = $null
try {
    $word = New-Object -ComObject Word.Application
    $word.Visible = $false
    $word.DisplayAlerts = 0

    foreach ($docx in $docxFiles) {
        $document = $word.Documents.Open($docx.FullName, $false, $false)
        try {
            foreach ($toc in @($document.TablesOfContents)) {
                $toc.Update()
            }
            $document.Fields.Update() | Out-Null
            foreach ($section in @($document.Sections)) {
                $section.Headers.Item(1).Range.Fields.Update() | Out-Null
                $section.Footers.Item(1).Range.Fields.Update() | Out-Null
            }
            $document.Save()
            $pdfPath = [System.IO.Path]::ChangeExtension($docx.FullName, '.pdf')
            $document.ExportAsFixedFormat($pdfPath, 17)
            Write-Output $pdfPath
        }
        finally {
            $document.Close($false)
        }
    }
}
finally {
    if ($null -ne $word) {
        $word.Quit()
        [System.Runtime.InteropServices.Marshal]::ReleaseComObject($word) | Out-Null
    }
    [GC]::Collect()
    [GC]::WaitForPendingFinalizers()
}
