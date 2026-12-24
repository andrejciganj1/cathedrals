// The languages the player can switch between (L key, or the settings menu), in switch order.
// English is the source; every other language mirrors it (tools/content_check.mjs).
import * as en from "./en.js";
import * as hr from "./hr.js";
import * as de from "./de.js";
import * as it from "./it.js";
import * as fr from "./fr.js";

export const LANGS = { en, hr, de, it, fr };
export const LANG_CODES = Object.keys(LANGS);
