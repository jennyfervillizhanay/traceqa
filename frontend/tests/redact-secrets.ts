import { readFileSync, writeFileSync, existsSync } from "node:fs";
import type {
  Reporter,
  TestCase,
  TestError,
  TestResult,
  TestStep,
} from "@playwright/test/reporter";
const secrets = readFileSync(new URL("../../.env", import.meta.url), "utf8")
  .split("\n")
  .flatMap((line) => {
    const split = line.indexOf("=");
    if (split < 0) return [];
    const key = line.slice(0, split),
      value = line.slice(split + 1);
    return /PASSWORD|TOKEN|SECRET/.test(key) && value.length >= 12
      ? [value]
      : [];
  });
function redact(value: string | undefined) {
  if (value === undefined) return value;
  return secrets.reduce(
    (text, secret) => text.split(secret).join("[REDACTADO]"),
    value,
  );
}
function cleanError(error: TestError | undefined) {
  if (!error) return;
  error.message = redact(error.message);
  error.stack = redact(error.stack);
  error.value = redact(error.value);
  error.snippet = redact(error.snippet);
  error.errorContext = redact(error.errorContext);
  if (error.cause) cleanError(error.cause);
}
// Runs before the console and HTML reporters; no secret values are printed or attached.
export default class RedactSecrets implements Reporter {
  onError(error: TestError) {
    cleanError(error);
  }
  onStepBegin(_test: TestCase, _result: TestResult, step: TestStep) {
    step.title = redact(step.title)!;
  }
  onStepEnd(_test: TestCase, _result: TestResult, step: TestStep) {
    step.title = redact(step.title)!;
    cleanError(step.error);
  }
  onTestEnd(_test: TestCase, result: TestResult) {
    for (const error of result.errors) cleanError(error);
    for (const attachment of result.attachments) {
      if (!/text|json/.test(attachment.contentType)) continue;
      if (attachment.path && existsSync(attachment.path))
        writeFileSync(
          attachment.path,
          redact(readFileSync(attachment.path, "utf8"))!,
        );
      if (attachment.body)
        attachment.body = Buffer.from(
          redact(attachment.body.toString("utf8"))!,
        );
    }
  }
}
