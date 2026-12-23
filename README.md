# Bostadsletare

Letar tvåor att hyra i Linköping hos åtta hyresvärdar, flera gånger per dygn (GitHub avgör exakt när, som tätast ungefär en gång i timmen), och visar dem på en webbsida.

- `sok.py` läser hyresvärdarnas söksidor och skriver `docs/bostader.json` och `docs/status.json`.
- `docs/index.html` är webbsidan.
- `.github/workflows/sok.yml` kör sökningen och uppdaterar sidan. Kör den direkt under **Actions > Leta bostäder > Run workflow**.

Om en hyresvärd inte går att läsa ligger de gamla annonserna kvar, och sidan säger till. Då behöver oftast den värdens läsare i `sok.py` rättas.

För att visa sidan på webben: gör projektet offentligt och välj **GitHub Actions** under **Settings > Pages > Source**.
