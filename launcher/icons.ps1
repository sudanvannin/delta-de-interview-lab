# Icones do delta (o mesmo delta do favicon do app): .ico do Delta.exe e PNGs da versao mobile.
#   . .\launcher\icons.ps1; Write-DeltaIco launcher\delta.ico; Write-MobileIcons studio\static\mobile
Add-Type -AssemblyName System.Drawing

# PNG do icone. -FullBleed: fundo no quadrado inteiro e delta menor no centro (iOS e Android aplicam a propria mascara).
function New-DeltaPng([int]$Size, [switch]$FullBleed) {
    $bmp = New-Object System.Drawing.Bitmap $Size, $Size
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
    $g.Clear([System.Drawing.Color]::Transparent)
    $s = $Size / 48.0
    $bgBrush = New-Object System.Drawing.SolidBrush ([System.Drawing.ColorTranslator]::FromHtml("#0F1012"))
    if ($FullBleed) {
        $g.FillRectangle($bgBrush, 0, 0, $Size, $Size)
        # zona segura do icone mascaravel: circulo de 80% do lado; o delta ocupa ~65% no centro
        $k = 0.72
        $g.TranslateTransform([single]($Size * (1 - $k) / 2), [single]($Size * (1 - $k) / 2))
        $g.ScaleTransform([single]$k, [single]$k)
    } else {
        # fundo: quadrado arredondado (rx 11 no viewBox 48x48), cor --bg do tema
        $r = 11 * $s
        $bg = New-Object System.Drawing.Drawing2D.GraphicsPath
        $bg.AddArc(0, 0, 2 * $r, 2 * $r, 180, 90)
        $bg.AddArc($Size - 2 * $r, 0, 2 * $r, 2 * $r, 270, 90)
        $bg.AddArc($Size - 2 * $r, $Size - 2 * $r, 2 * $r, 2 * $r, 0, 90)
        $bg.AddArc(0, $Size - 2 * $r, 2 * $r, 2 * $r, 90, 90)
        $bg.CloseFigure()
        $g.FillPath($bgBrush, $bg)
    }
    # traco do delta (path do favicon: M31.5 9.5 C27.5 6 17 7 18 12.5 c.8 4.4 14 7.4 14 16.5 a8 8 0 1 1 -16 0 c0 -6 5 -9 9.5 -10.5)
    $p = New-Object System.Drawing.Drawing2D.GraphicsPath
    function P([double]$x, [double]$y) { New-Object System.Drawing.PointF ([single]($x * $s)), ([single]($y * $s)) }
    $p.AddBezier((P 31.5 9.5), (P 27.5 6), (P 17 7), (P 18 12.5))
    $p.AddBezier((P 18 12.5), (P 18.8 16.9), (P 32 19.9), (P 32 29))
    $p.AddArc([single](16 * $s), [single](21 * $s), [single](16 * $s), [single](16 * $s), 0, 180)
    $p.AddBezier((P 16 29), (P 16 23), (P 21 20), (P 25.5 18.5))
    $pen = New-Object System.Drawing.Pen ([System.Drawing.ColorTranslator]::FromHtml("#8EA2FF")), ([single](4.6 * $s))
    $pen.StartCap = [System.Drawing.Drawing2D.LineCap]::Round
    $pen.EndCap = [System.Drawing.Drawing2D.LineCap]::Round
    $pen.LineJoin = [System.Drawing.Drawing2D.LineJoin]::Round
    $g.DrawPath($pen, $p)
    $ms = New-Object System.IO.MemoryStream
    $bmp.Save($ms, [System.Drawing.Imaging.ImageFormat]::Png)
    $g.Dispose(); $bmp.Dispose()
    return , $ms.ToArray()
}

# .ico com varios tamanhos (imagens PNG dentro do ICO).
function Write-DeltaIco([string]$Path) {
    $sizes = 16, 24, 32, 48, 64, 128, 256
    $pngs = @($sizes | ForEach-Object { , (New-DeltaPng $_) })
    $fs = [System.IO.File]::Create($Path)
    $w = New-Object System.IO.BinaryWriter $fs
    $w.Write([UInt16]0); $w.Write([UInt16]1); $w.Write([UInt16]$sizes.Count)     # ICONDIR
    $offset = 6 + 16 * $sizes.Count
    for ($i = 0; $i -lt $sizes.Count; $i++) {                                        # ICONDIRENTRY
        $dim = if ($sizes[$i] -ge 256) { 0 } else { $sizes[$i] }
        $w.Write([byte]$dim); $w.Write([byte]$dim); $w.Write([byte]0); $w.Write([byte]0)
        $w.Write([UInt16]1); $w.Write([UInt16]32)
        $w.Write([UInt32]$pngs[$i].Length); $w.Write([UInt32]$offset)
        $offset += $pngs[$i].Length
    }
    foreach ($png in $pngs) { $w.Write($png) }
    $w.Close()
}

# PNGs da versao mobile: tela inicial do iPhone (180), Android/manifest (192, 512) e mascaravel (512).
function Write-MobileIcons([string]$Dir) {
    [System.IO.File]::WriteAllBytes((Join-Path $Dir "icon-180.png"), (New-DeltaPng 180 -FullBleed))
    [System.IO.File]::WriteAllBytes((Join-Path $Dir "icon-192.png"), (New-DeltaPng 192))
    [System.IO.File]::WriteAllBytes((Join-Path $Dir "icon-512.png"), (New-DeltaPng 512))
    [System.IO.File]::WriteAllBytes((Join-Path $Dir "icon-maskable-512.png"), (New-DeltaPng 512 -FullBleed))
}
