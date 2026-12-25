// SPDX-License-Identifier: GPL-2.0-or-later
// Copyright (C) 2026 Abhishek Sengar

const COPIED_MESSAGE_MILLISECONDS = 1600;
const VISIBLE_EMAIL_CHARACTERS = 2;
const EMAIL_MASK = "•••";
const NARROW_SCREEN = "(max-width: 900px)";

document.querySelectorAll(".copy").forEach(setUpCopyButton);
document.querySelectorAll("[data-email-user]").forEach(setUpEmailButton);
document.querySelectorAll(".sidebar details").forEach(collapseOnNarrowScreen);

function setUpCopyButton(button) {
  if (!navigator.clipboard) return;
  button.hidden = false;
  button.addEventListener("click", async () => {
    await navigator.clipboard.writeText(button.parentElement.querySelector("code").textContent);
    button.textContent = "Copied";
    setTimeout(() => (button.textContent = "Copy"), COPIED_MESSAGE_MILLISECONDS);
  });
}

function collapseOnNarrowScreen(details) {
  details.open = !window.matchMedia(NARROW_SCREEN).matches;
}

function setUpEmailButton(button) {
  const { emailUser, emailDomain } = button.dataset;
  button.querySelector("[data-email-text]").textContent = maskEmail(emailUser, emailDomain);
  button.hidden = false;
  button.addEventListener("click", () => {
    window.location.href = `mailto:${emailUser}@${emailDomain}`;
  });
}

function maskEmail(user, domain) {
  const topLevelStart = domain.lastIndexOf(".");
  const visibleUser = user.slice(0, VISIBLE_EMAIL_CHARACTERS);
  const visibleDomain = domain.slice(0, Math.min(VISIBLE_EMAIL_CHARACTERS, topLevelStart));
  return `${visibleUser}${EMAIL_MASK}@${visibleDomain}${EMAIL_MASK}${domain.slice(topLevelStart)}`;
}
