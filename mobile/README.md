# Grant Audit Ready: phone app (Expo, started Dec 1, 2026)

The first step toward native iOS and Android apps. It is a React Native app built with Expo SDK 58 and TypeScript.

What works now:
- Lists the same recorded Muse Ember runs as the web app (read from `https://grantaudit.aizoya.com/demo-runs.json`).
- Shows each report: cost, findings, the source quote and page behind every finding, checks passed and quotes dropped.
- Opens the web app to check your own PDFs.

What it does not do yet: upload PDFs from the phone. The phone never calls the model directly; live checks will go through the same server endpoint as the web app (`api/check.py`), where the API key and the cost cap stay.

Verified here: `npm run typecheck` passes and `npx expo export --platform android` bundles (595 modules). Not yet run on a device or simulator, and not in any app store.

Run it:
```
cd mobile
npm install
npx expo start
```
Then scan the QR code with Expo Go.

Next steps:
1. Document picker plus upload to `api/check.py` (three PDFs or one combined report).
2. Tap a finding to see the highlighted source page, as on the web.
3. Save reports on the device and share them as PDF with the CPA.
4. TestFlight and Google Play internal testing, then store release.
