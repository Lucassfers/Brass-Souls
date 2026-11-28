$ErrorActionPreference = 'Stop'
$buildRoot = 'D:\Programacao\BrassSouls\Assets\Art\Models\Vilarejo\Fonte~\_det_build'
$resolvedRoot = (Resolve-Path -LiteralPath $buildRoot).Path
if ($resolvedRoot -cne $buildRoot) { throw 'Unexpected resolved build path' }
if ((Get-Item -LiteralPath $resolvedRoot).Attributes -band [IO.FileAttributes]::ReparsePoint) {
    throw 'Build root is a reparse point'
}
$entries = @(Get-ChildItem -LiteralPath $resolvedRoot -Recurse -Force)
foreach ($entry in $entries) {
    if (-not $entry.FullName.StartsWith($buildRoot + '\', [StringComparison]::OrdinalIgnoreCase)) {
        throw 'Entry outside the authorized build directory'
    }
    if ($entry.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Reparse point in build directory' }
    if (-not $entry.PSIsContainer -and $entry.Extension -notin @('.fbx', '.blend', '.blend1')) {
        throw ('Unexpected file type: ' + $entry.FullName)
    }
}
# Remove only individually inspected generated files. Directories must be empty;
# no recursive removal and no Force switch are used.
foreach ($entry in ($entries | Where-Object { -not $_.PSIsContainer })) {
    Remove-Item -LiteralPath $entry.FullName
}
foreach ($entry in ($entries | Where-Object { $_.PSIsContainer } | Sort-Object { $_.FullName.Length } -Descending)) {
    if (@(Get-ChildItem -LiteralPath $entry.FullName -Force).Count -ne 0) { throw 'Directory is not empty' }
    Remove-Item -LiteralPath $entry.FullName
}
if (@(Get-ChildItem -LiteralPath $buildRoot -Force).Count -ne 0) { throw 'Build root is not empty' }
Remove-Item -LiteralPath $buildRoot
Write-Output 'Temporary build removed using individual file deletion and empty-directory removal.'
