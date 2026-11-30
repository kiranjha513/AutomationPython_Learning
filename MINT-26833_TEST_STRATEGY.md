# MINT-26833 Test Strategy and Test Cases

Assumption: MINT-26833 maps to Oppia issue #26833, which tracks migration of
`logged-out-user` acceptance specs from Puppeteer to Playwright.

## Objective

Validate that each migrated logged-out-user acceptance test preserves the
original user behavior while following Playwright conventions and remaining
stable on desktop, mobile, local runs, and stress-test runs.

## Scope

In scope:

- Migration of specs from:
  - `core/tests/puppeteer-acceptance-tests/specs/logged-out-user`
  - to `core/tests/playwright-acceptance-tests/specs/logged-out-user`
- Updating `core/tests/ci-test-suite-configs/acceptance.json`.
- Adding or updating Playwright utility methods under
  `core/tests/playwright-acceptance-tests/utilities`.
- Local desktop and mobile acceptance test verification.
- Fork-based stress testing with 100 desktop and 100 mobile runs.

Out of scope:

- Product behavior changes unrelated to Puppeteer-to-Playwright parity.
- Redesign of page flows, routes, or content.
- Replacing existing screenshots unless the migrated test requires visual
  baseline coverage.

## Entry Criteria

- The original Puppeteer spec behavior is understood.
- The corresponding Playwright utilities are identified.
- Test data setup requirements are known, including users, explorations, blog
  posts, classrooms, topics, voiceovers, and language settings.
- The target suite can be run through:

```bash
python -m scripts.run_acceptance_tests --suite={suite_name}
python -m scripts.run_acceptance_tests --suite={suite_name} --mobile
```

## Exit Criteria

- Old Puppeteer spec is removed or no longer referenced.
- New Playwright spec exists in the logged-out-user Playwright folder.
- `acceptance.json` points to the Playwright spec and uses
  `"framework": "playwright"`.
- Desktop run passes locally.
- Mobile run passes locally.
- Stress workflow passes 200 total runs:
  - 100 desktop
  - 100 mobile
- Video or trace evidence is captured and linked.
- No new flaky waits, hard-coded sleeps, or environment-specific assumptions are
  introduced.

## Test Strategy

### 1. Migration Parity

For every spec, compare the Puppeteer test flow with the Playwright flow and
verify that:

- The same page or feature is reached.
- The same user-visible action is performed.
- The same assertion is preserved or strengthened.
- Existing mobile-specific behavior is retained.
- Existing skips for unsupported environments are retained with clear reasons.

### 2. Desktop and Mobile Coverage

Every suite must be run in both desktop and mobile mode. Mobile-specific checks
must cover hamburger menus, collapsed navigation, carousel behavior, scroll
positions, and viewport-dependent buttons.

### 3. External Link Handling

External links should not make tests depend on third-party page load success.
For external destinations, prefer asserting the `href`, URL pattern, or new-tab
target instead of waiting for the external page to fully load.

### 4. Flake Prevention

Use Playwright locators and web-first assertions:

- Prefer `expect(locator).toBeVisible()` over manual polling.
- Prefer `expect(page).toHaveURL()` over fixed delays.
- Wait for new pages using Playwright page events when links open tabs.
- Avoid arbitrary sleeps.
- Keep selectors user-facing where possible, such as role, text, label, or test
  ids already used by the project.

### 5. Evidence Requirements

For assignment or review, provide:

- Branch link.
- Summary of files changed.
- Local desktop result.
- Local mobile result.
- Desktop video or trace.
- Mobile video or trace.
- Stress-test workflow link with 200 passing runs.

## Test Cases

| ID | Area / Spec | Preconditions | Steps | Expected Result |
| --- | --- | --- | --- | --- |
| TC-001 | `deny-access-to-dashboards-and-actions-without-login` | User is logged out. | Navigate directly to creator dashboard, learner dashboard, moderator page, preferences page, and topics/skills dashboard. | Logged-out user cannot access protected pages and is redirected or blocked with the expected sign-in/access behavior. |
| TC-002 | `deny-access-to-dashboards-and-actions-without-login` | User is logged out and an exploration is available. | Try to add an exploration to Play Later. | Action is blocked and user is prompted to sign in. |
| TC-003 | `play-through-lesson-while-getting-feedback-and-hints` | A published exploration with feedback, hints, and solution is available. | Start lesson as logged-out user, submit incorrect and correct answers, view feedback, request hints, view solution, and continue through cards. | Feedback, hints, solution, progress controls, and final card behavior match the Puppeteer flow on desktop and mobile. |
| TC-004 | `click-all-links-on-get-started-page` | Logged-out user starts from Get Started page. | Click or validate each Get Started link. | Internal links navigate correctly; external links have the expected destination without depending on third-party load. |
| TC-005 | `click-all-buttons-on-donation-thanks-page` | Donation thanks page is reachable. | Open page and activate each button. | Buttons are visible, clickable, and route to the expected internal or external destination. |
| TC-006 | `check-all-user-flow-of-parent-teacher` | Logged-out user starts from public site pages. | Navigate through parent/teacher flow, including footer or Teach page entry points, carousel interactions, and app download links. | Parent/teacher flow works on desktop and mobile; carousel assertions wait for visible text change. |
| TC-007 | `check-all-user-flow-of-partner` | Logged-out user starts from public site pages. | Navigate through partner flow and validate main calls to action. | Partner content, links, and buttons route correctly on desktop and mobile. |
| TC-008 | `click-all-buttons-on-teach-page` | Teach page is available. | Click all major Teach page calls to action, including Explore Lessons and app buttons. | Each button performs the expected navigation or exposes the expected external destination. |
| TC-009 | `click-all-buttons-on-contact-us-page` | Contact Us page is available. | Activate each Contact Us button or link. | Contact actions are visible and route to expected targets. |
| TC-010 | `crawl-main-oppia-pages` | Public pages are available. | Visit each main public Oppia page included in the crawl. | Pages load without console-blocking errors, unexpected 404s, or broken navigation. |
| TC-011 | `play-lesson-in-different-languages-and-listen-to-voiceovers` | Exploration supports multiple languages and voiceovers. | Change language, play lesson, trigger voiceover playback, and navigate cards. | Translated content and voiceover controls work in both desktop and mobile viewports. |
| TC-012 | `generate-and-play-automated-voiceovers` | Exploration allows automated voiceover generation. | Generate automated voiceovers and play them during lesson flow. | Automated voiceover is generated, available, and playable without breaking lesson navigation. |
| TC-013 | `visit-classroom-index-page` | Classroom index page is available. | Navigate to classroom index as logged-out user. | Classroom cards/content render correctly and links navigate as expected. |
| TC-014 | `click-all-links-in-oppia-footer` | Logged-out user is on a public page with footer visible. | Validate every footer link, including social and app-store links. | Internal footer links navigate correctly; external footer links have expected URLs. |
| TC-015 | `click-all-links-on-creator-guidelines-page` | Creator Guidelines page is available. | Validate all internal and external links on the page. | Internal links navigate; external links have expected `href` values. |
| TC-016 | `click-all-links-on-privacy-policy-page` | Privacy Policy page is available. | Validate links such as cookies, analytics, policy references, and internal routes. | Each link has the expected destination; third-party pages are not required to load. |
| TC-017 | `click-all-links-on-terms-page` | Terms page is available. | Validate all Terms page links and any bookmark/menu behavior. | Links point to correct targets; known mobile skips remain intentional and documented. |
| TC-018 | `browse-and-search-for-lessons-in-community-library` | Published explorations with ratings exist. | Navigate to Community Library, search/browse lessons, and validate ratings. | Lessons appear with expected titles and ratings; negative assertion can fail when rating is intentionally changed. |
| TC-019 | `choose-what-to-do-from-the-last-card-of-an-exploration` | Exploration reaches a final card with next-step options. | Complete exploration and choose available final-card actions. | Each final-card action is visible and leads to the expected next page or state. |
| TC-020 | `change-site-language-and-engage-with-original-exploration` | Site supports multiple languages and an exploration is published. | Change site language, open original exploration, and interact with lesson content. | Site language changes persist correctly and exploration remains playable. |
| TC-021 | `use-keyboard-shortcuts-to-navigate-and-shift-focus` | Exploration/player supports keyboard shortcuts. | Open shortcut help, close it, navigate cards with keyboard, and verify focus changes. | Keyboard shortcuts work, help modal appears/disappears, and focus shifts to expected elements. |
| TC-022 | `sign-in-and-save-exploration-progress` | Logged-out user starts an exploration that can be saved. | Play part of exploration, initiate sign-up/sign-in, continue, and verify progress is retained. | User can sign in from lesson flow and exploration progress is saved/restored. |
| TC-023 | `view-blog-posts` | Blog posts can be generated or are available in test mode. | Visit blog, verify tags, pagination, previous/next controls, and post content. | Blog list and pagination work; production-mode skip is retained if dummy posts cannot be generated. |
| TC-024 | `click-all-buttons-on-partnerships-page` | Partnerships page is available. | Activate main page buttons and blog post link. | Buttons navigate correctly; blog opens in expected tab or has expected destination. |
| TC-025 | Visual baseline specs | Spec includes screenshot comparison. | Run desktop and mobile in dev/prod modes where required. | Screenshot baselines exist and comparisons pass without unrelated UI diffs. |
| TC-026 | Acceptance config validation | Migrated spec and `acceptance.json` are updated. | Run the suite by its configured suite name. | Test runner resolves the Playwright spec and does not execute the removed Puppeteer spec. |
| TC-027 | Stress-test validation | Migrated branch is pushed to contributor fork. | Run `stress_test_acceptance_test.yml` for 100 desktop and 100 mobile runs. | All runs pass, or any failure is investigated with trace/video before assignment request. |

## Regression Checklist

- Logged-out access restrictions are not weakened.
- Public pages still render on desktop and mobile.
- Internal links do not regress.
- External links are validated without third-party flakiness.
- Language, voiceover, and lesson-player flows remain stable.
- Keyboard-only navigation remains covered.
- Screenshots are updated only when the expected UI genuinely changed.
- Acceptance suite config references the correct framework and spec path.

## Suggested Assignment Comment Template

```text
Hi maintainers,

I would like to request assignment for migrating
`logged-out-user/<spec-name>.spec.ts` from Puppeteer to Playwright under
MINT-26833 / Oppia #26833.

Changes:
- Moved the spec to `core/tests/playwright-acceptance-tests/specs/logged-out-user/`.
- Updated `core/tests/ci-test-suite-configs/acceptance.json` to use
  `"framework": "playwright"`.
- Added/updated the following Playwright helpers:
  - <helper-1>
  - <helper-2>
- Removed the old Puppeteer spec.

Verification:
- Desktop local run: passed.
- Mobile local run: passed.
- Stress test: 100 desktop + 100 mobile passed.
- Stress workflow link: <link>
- Desktop video/trace: <link>
- Mobile video/trace: <link>

Please review and assign the spec if this looks good.
```
