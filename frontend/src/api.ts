export class ApiError extends Error {
  constructor(
    public code: string,
    public status: number,
    public retryAfter: number,
  ) {
    super(code);
  }
}
let csrf = "";
export function setCSRF(value: string) {
  csrf = value;
}
export async function api<T>(
  path: string,
  options: RequestInit = {},
): Promise<T> {
  const headers = new Headers(options.headers);
  if (options.body && !(options.body instanceof FormData))
    headers.set("Content-Type", "application/json");
  if (options.method && options.method !== "GET")
    headers.set("X-CSRF-Token", csrf);
  const response = await fetch(`/api/v1${path}`, {
    ...options,
    headers,
    credentials: "same-origin",
  });
  const payload = await response.json();
  if (!response.ok)
    throw new ApiError(
      payload.error?.code ?? "request_failed",
      response.status,
      Number(response.headers.get("Retry-After") ?? 0),
    );
  return payload as T;
}
export function message(error: unknown): string {
  if (error instanceof ApiError) {
    const messages: Record<string, string> = {
      invalid_credentials:
        "The credentials could not be verified. Check your details and try again.",
      login_temporarily_locked: "Too many attempts. Try again in 15 minutes.",
      csrf_rejected:
        "Your session needs refreshing. Reload the page and try again.",
      authentication_required: "Please sign in again.",
      invalid_input: "Check the submitted fields and try again.",
      sector_suggestion_limit_reached:
        "Today’s sector suggestion allowance is full. You can still enter and review settings manually.",
      sector_suggestions_unavailable:
        "AI suggestions could not be validated. Enter or edit the sector settings manually, then review them before saving.",
      live_suggestions_unconfigured:
        "Live sector suggestions are not configured. You can enter and review settings manually.",
      permission_denied: "Your role does not permit this action.",
      referral_pilot_disabled: "Enable and configure the referral pilot first.",
      referrer_not_eligible:
        "The referrer needs an active business and a valid active subscription.",
      invalid_or_self_referral:
        "Check the referral code and choose a different business.",
      referral_already_attributed:
        "This business already has a referral attribution.",
      referral_requires_new_onboarding:
        "Attribute the referral before this business has a verified payment.",
      referral_not_eligible:
        "Check the referral status and both businesses’ active subscriptions.",
      referral_payment_not_eligible:
        "Choose this business’s verified payment, paid after attribution, meeting the saved minimum and carrying an external receipt reference.",
      referral_payment_already_used:
        "This external receipt has already qualified a referral.",
      referral_payment_conflict:
        "This referral already qualified against a different payment.",
      referral_not_granted: "Only a granted credit can be marked applied.",
      cannot_verify_own_payment:
        "Ask a different super-admin to verify your payment entry.",
      void_requires_reason: "Provide a reason before voiding this payment.",
      invalid_logo:
        "Choose a valid PNG, JPEG or WebP, at most 4096 pixels per side.",
      logo_too_large: "Choose an image smaller than 1 MB.",
    };
    return (
      messages[error.code] ??
      "The request could not be completed. Please try again."
    );
  }
  return "Could not connect. Check your connection and try again.";
}
