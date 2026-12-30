// Where a model, texture or sound lives. A page opened with a double
// click may not read its neighbours, so then app/pack.js carries them.
export const fileUrl = (path) => globalThis.LOCO_FILES?.[path] || new URL(path, document.baseURI).href
