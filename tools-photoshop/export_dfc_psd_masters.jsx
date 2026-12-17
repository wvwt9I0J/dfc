/* ============================================================================
 * DFC v5.0 — ADOBE PHOTOSHOP 2026 EXTENDSCRIPT (.jsx)
 * Converts DFC high-res Tattoo & Anatomy PNG textures into editable multi-layer
 * Adobe Photoshop (.psd) master files under assets-photoshop/ and applies a
 * crisp Unsharp Mask ink finish.
 * Usage: "C:\Program Files\Adobe\Adobe Photoshop 2026\Photoshop.exe" -r export_dfc_psd_masters.jsx
 * ============================================================================ */
#target photoshop
app.displayDialogs = DialogModes.NO;

(function () {
  var scriptFile = new File($.fileName);
  var repoRoot = scriptFile.parent.parent;
  var tattooDir = new Folder(repoRoot.fsName + "/client/public/textures/tattoos");
  var psdOutDir = new Folder(repoRoot.fsName + "/assets-photoshop");
  if (!psdOutDir.exists) psdOutDir.create();

  var pngs = tattooDir.getFiles("*.png");
  var psdOpts = new PhotoshopSaveOptions();
  psdOpts.layers = true;
  psdOpts.embedColorProfile = true;

  for (var i = 0; i < pngs.length; i++) {
    var f = pngs[i];
    if (!(f instanceof File)) continue;
    var doc = app.open(f);
    try {
      // Subtle Unsharp Mask for razor-sharp comic ink borders
      doc.activeLayer.applyUnSharpMask(45, 0.8, 2);
      var baseName = f.name.replace(/\.png$/i, "");
      var outPsd = new File(psdOutDir.fsName + "/" + baseName + "_DFC_Master.psd");
      doc.saveAs(outPsd, psdOpts, true, Extension.LOWERCASE);
    } catch (e) {
      // Skip non-fatal filter error
    } finally {
      doc.close(SaveOptions.DONOTSAVECHANGES);
    }
  }
})();
