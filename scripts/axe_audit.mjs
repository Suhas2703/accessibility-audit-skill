#!/usr/bin/env node
// Runtime accessibility scan with axe-core in a real browser.
//
// Usage: node axe_audit.mjs <urls...> [--out report.json] [--tags tag1,tag2]
//
// Exit codes: 0 = all pages scanned (with or without violations),
//             1 = a page could not be scanned,
//             2 = usage error, or a missing dependency or browser.

import { writeFile } from 'node:fs/promises';
import { createRequire } from 'node:module';
import path from 'node:path';
import { pathToFileURL } from 'node:url';
import { stripVTControlCharacters } from 'node:util';

const DEFAULT_TAGS = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa', 'best-practice'];
const IMPACT_ORDER = ['critical', 'serious', 'moderate', 'minor'];
const MAX_ELEMENTS = 5;
const USAGE = 'Usage: node axe_audit.mjs <urls...> [--out report.json] [--tags tag1,tag2]';

function fail(message) {
  console.error(message);
  process.exit(2);
}

function parseArgs(argv) {
  const options = { urls: [], out: null, tags: DEFAULT_TAGS };
  for (let i = 0; i < argv.length; i += 1) {
    const arg = argv[i];
    if (arg === '--help' || arg === '-h') {
      console.log(USAGE);
      process.exit(0);
    } else if (arg === '--out' || arg === '--tags') {
      const value = argv[(i += 1)];
      if (!value || value.startsWith('--')) fail(`${arg} needs a value.\n${USAGE}`);
      if (arg === '--out') options.out = value;
      else options.tags = value.split(',').map((tag) => tag.trim()).filter(Boolean);
    } else if (arg.startsWith('-')) {
      fail(`Unknown option: ${arg}\n${USAGE}`);
    } else if (!/^(https?|file):\/\//i.test(arg)) {
      fail(`Not a URL (use http://, https:// or file://): ${arg}\n${USAGE}`);
    } else {
      options.urls.push(arg);
    }
  }
  if (options.urls.length === 0) fail(USAGE);
  return options;
}

// Look next to this script first, then in the folder where the command runs.
// The second step matters when the skill is installed in the home folder.
async function load(name) {
  try {
    return await import(name);
  } catch (error) {
    if (error.code !== 'ERR_MODULE_NOT_FOUND') throw error;
  }
  const require = createRequire(path.join(process.cwd(), 'package.json'));
  return import(pathToFileURL(require.resolve(name)).href);
}

async function loadDependencies() {
  try {
    const playwright = await load('playwright');
    const axe = await load('@axe-core/playwright');
    return {
      chromium: playwright.chromium ?? playwright.default.chromium,
      AxeBuilder: axe.AxeBuilder ?? axe.default?.default ?? axe.default,
    };
  } catch (error) {
    if (!['ERR_MODULE_NOT_FOUND', 'MODULE_NOT_FOUND'].includes(error.code)) throw error;
    return fail(
      [
        'Missing dependencies: playwright and @axe-core/playwright. Install them with:',
        '',
        '  npm install --save-dev playwright @axe-core/playwright',
        '  npx playwright install chromium',
      ].join('\n'),
    );
  }
}

async function launch(chromium) {
  try {
    return await chromium.launch();
  } catch (error) {
    if (!/Executable doesn't exist|playwright install/i.test(error.message)) throw error;
    return fail('The browser is missing. Install it with:\n\n  npx playwright install chromium');
  }
}

// wcag1411 -> 1.4.11. Level tags such as wcag21aa do not match.
function criteria(tags) {
  return tags
    .map((tag) => /^wcag(\d)(\d)(\d+)$/.exec(tag))
    .filter(Boolean)
    .map(([, principle, guideline, rest]) => `${principle}.${guideline}.${rest}`);
}

function oneLine(text, max = 160) {
  const flat = String(text ?? '').replace(/\s+/g, ' ').trim();
  return flat.length > max ? `${flat.slice(0, max - 3)}...` : flat;
}

function code(text) {
  const flat = oneLine(text);
  return flat.includes('`') ? `\`\` ${flat} \`\`` : `\`${flat}\``;
}

// Put tags in code spans, so that Markdown viewers do not hide them.
const markTags = (text) => oneLine(text, 300).replace(/<[^<>]+>/g, '`$&`');

function describe(rule) {
  const wcag = criteria(rule.tags);
  const lines = [
    `### ${(rule.impact ?? 'unknown').toUpperCase()}: ${markTags(rule.help)} (${rule.id})`,
    '',
    `- WCAG: ${wcag.length ? wcag.join(', ') : 'best practice'}`,
    `- Elements: ${rule.nodes.length}`,
    `- Help: ${rule.helpUrl}`,
  ];
  for (const node of rule.nodes.slice(0, MAX_ELEMENTS)) {
    lines.push(`- ${code(node.target.flat().join(' '))}: ${code(node.html)}`);
    const checks = [...node.any, ...node.all, ...node.none];
    if (checks.length) lines.push(`  - ${markTags(checks[0].message)}`);
  }
  if (rule.nodes.length > MAX_ELEMENTS) {
    lines.push(`- ...and ${rule.nodes.length - MAX_ELEMENTS} more`);
  }
  return [...lines, ''];
}

function toMarkdown(result) {
  const lines = [`## ${result.url}`, ''];
  if (result.error) return [...lines, `Could not scan this page: ${markTags(result.error)}`, ''].join('\n');

  const rank = (rule) => {
    const index = IMPACT_ORDER.indexOf(rule.impact);
    return index < 0 ? IMPACT_ORDER.length : index;
  };
  const violations = [...result.violations].sort(
    (a, b) => rank(a) - rank(b) || b.nodes.length - a.nodes.length,
  );
  const counts = IMPACT_ORDER.map(
    (impact) => `${impact}: ${violations.filter((rule) => rule.impact === impact).length}`,
  );
  lines.push(`Rules with violations: ${violations.length} (${counts.join(', ')})`, '');
  if (result.finalUrl !== result.url) {
    lines.push(`Note: the browser ended up at ${result.finalUrl}. Check that this is the page you meant.`, '');
  }
  for (const rule of violations) lines.push(...describe(rule));
  if (result.incomplete.length) {
    lines.push('### Needs manual review', '', 'axe could not decide these:', '');
    for (const rule of result.incomplete) {
      lines.push(`- ${markTags(rule.help)} (${rule.id}): ${rule.nodes.length} element(s)`);
    }
    lines.push('');
  }
  return lines.join('\n');
}

async function scan(browser, AxeBuilder, url, tags) {
  const context = await browser.newContext();
  try {
    const page = await context.newPage();
    const response = await page.goto(url, { waitUntil: 'load', timeout: 30_000 });
    if (response && response.status() >= 400) throw new Error(`HTTP ${response.status()}`);
    // Give client-side apps time to render. Pages that poll never become idle.
    await page.waitForLoadState('networkidle', { timeout: 5_000 }).catch(() => {});
    const results = await new AxeBuilder({ page }).withTags(tags).analyze();
    return {
      url,
      // Ignore case: browsers normalize Windows drive letters in file URLs.
      finalUrl: page.url().toLowerCase() === new URL(url).href.toLowerCase() ? url : page.url(),
      violations: results.violations,
      incomplete: results.incomplete,
    };
  } catch (error) {
    // Playwright adds a colored call log after the first line.
    return { url, error: stripVTControlCharacters(error.message).split('\n')[0] };
  } finally {
    await context.close();
  }
}

const { urls, out, tags } = parseArgs(process.argv.slice(2));
const { chromium, AxeBuilder } = await loadDependencies();
const browser = await launch(chromium);
const results = [];
try {
  for (const url of urls) results.push(await scan(browser, AxeBuilder, url, tags));
} finally {
  await browser.close();
}

console.log(`# axe-core runtime scan\n\nTags: ${tags.join(', ')}\n`);
for (const result of results) console.log(toMarkdown(result));
if (out) {
  await writeFile(out, `${JSON.stringify({ tags, results }, null, 2)}\n`);
  console.log(`Full JSON report: ${out}`);
}
process.exitCode = results.some((result) => result.error) ? 1 : 0;
