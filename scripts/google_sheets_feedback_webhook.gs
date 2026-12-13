/**
 * OasisGuard AI v0.7.1 — Private Google Sheets Durable Feedback Webhook (Free)
 *
 * Setup (2 minutes):
 * 1. Create a private Google Sheet in your team Drive (do not share publicly).
 * 2. Open Extensions -> Apps Script, paste this file, and click Deploy -> New deployment -> Web app.
 * 3. Execute as: "Me"; Who has access: "Anyone" (only the unguessable deployment URL is kept secret
 *    in Render's server-side OASISGUARD_FEEDBACK_WEBHOOK_URL env var — never exposed to browsers).
 * 4. Copy the Web App URL into Render -> Environment -> OASISGUARD_FEEDBACK_WEBHOOK_URL.
 */
function doPost(e) {
  var sheet = SpreadsheetApp.getActiveSpreadsheet().getActiveSheet();
  if (sheet.getLastRow() === 0) {
    sheet.appendRow([
      "submitted_at", "app_version", "participant_role", "device_type",
      "workspace", "lang", "ease_of_use", "task_completion",
      "clarity_of_results", "assistant_quality", "what_was_useful", "no_issues_encountered", "encountered_issues",
      "improvement_suggestions"
    ]);
  }
  var data = JSON.parse(e.postData.contents || "{}");
  sheet.appendRow([
    data.submitted_at || new Date().toISOString(),
    data.app_version || "0.7.1",
    data.participant_role || "",
    data.device_type || "",
    data.workspace || "",
    data.lang || "",
    data.ease_of_use || "",
    data.task_completion || "",
    data.clarity_of_results || "",
    data.assistant_quality === null || data.assistant_quality === undefined ? "" : data.assistant_quality,
    data.what_was_useful || "",
    data.no_issues_encountered ? "true" : "false",
    data.encountered_issues || "",
    data.improvement_suggestions || ""
  ]);
  return ContentService.createTextOutput(JSON.stringify({ ok: true }))
    .setMimeType(ContentService.MimeType.JSON);
}
