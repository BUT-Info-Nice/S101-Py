#!/usr/bin/env node
/**
 * sync-auteurs.mjs — copie auteurs.txt (à la racine du projet) dans public/
 * pour que Vite le place à la racine du build (artefact de livraison R101).
 */
import { copyFileSync, existsSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);
const root = resolve(__dirname, "..", "..");
const source = resolve(root, "auteurs.txt");
const target = resolve(__dirname, "..", "public", "auteurs.txt");

if (!existsSync(source)) {
  // On continue : un auteurs.txt manquant doit être signalé, pas bloquer le build.
  console.warn(`⚠ auteurs.txt introuvable à la racine du projet : ${source}`);
  console.warn(
    "  → créez-le (voir README) — la page auteurs ne sera pas dérivée.",
  );
  process.exit(0);
}
copyFileSync(source, target);
console.log(`✓ auteurs.txt copié → ${target}`);
