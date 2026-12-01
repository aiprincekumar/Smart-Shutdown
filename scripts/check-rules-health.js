/**
 * Project Rules Health Sentinel
 * Validates canonical rules binary parity, single UTF-8 BOM, size headroom,
 * balanced code fences, pure English prose, and absence of legacy rule archives.
 * Adheres strictly to Universal Rule 28 (< 280 lines, fn <= 50 lines, nesting <= 3).
 */

import fs from 'fs';
import path from 'path';
import crypto from 'crypto';
import { fileURLToPath } from 'url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const projectRoot = path.resolve(__dirname, '..');

const GLOBAL_RULES_DIR = path.resolve('C:/Users/Atul Verma/.gemini/config/rules');
const LOCAL_RULES_DIR = path.resolve(projectRoot, '.agents/rules');
const RECOM_LIMIT = 20 * 1024; // 20 KB recommended ceiling
const HARD_LIMIT = 24 * 1024;  // 24 KB hard ceiling
const UTF8_BOM = Buffer.from([0xef, 0xbb, 0xbf]);
const DEVANAGARI_RE = /[\u0900-\u097F]/;

const CANONICAL_RULES = [
  'agent_commander.md',
  'changes_commander.md',
  'code_commander.md',
  'departmental_rules.md',
  'desktop_skills_blueprint.md',
  'dynamic_departments_matrix.md',
  'foundation_core.md',
  'mcp_commander.md',
  'prompt_commander.md',
  'qa_commander.md',
  'rules_navigator.md',
  'saas_skills_blueprint.md',
  'skill_commander.md',
  'slash_commander.md',
  'universal_rules.md'
];

const LEGACY_ENTRIES = [
  'departments_archive',
  'archive',
  'dept_index.md',
  'CODE_MODULARITY_AND_SCALABLE_ARCHITECTURE.md',
  'PHASE_WISE_PROMPT_GENERATION_ARCHITECTURE.md',
  'architecture_recommendation.md',
  'git_commander.md',
  'master_rules_navigator.md',
  'special_operations_guide.md'
];
const isFixMode = process.argv.includes('--fix');

function computeMD5(filePath) {
  return crypto.createHash('md5').update(fs.readFileSync(filePath)).digest('hex');
}

function hasBomAt(buf, offset) {
  return buf.length >= offset + 3
    && buf[offset] === 0xef
    && buf[offset + 1] === 0xbb
    && buf[offset + 2] === 0xbf;
}

function verifySingleBOM(filePath, isFix) {
  const buf = fs.readFileSync(filePath);
  const validSingle = hasBomAt(buf, 0) && !hasBomAt(buf, 3);
  if (validSingle || !isFix) {
    return validSingle;
  }

  let offset = 0;
  while (hasBomAt(buf, offset)) {
    offset += 3;
  }
  fs.writeFileSync(filePath, Buffer.concat([UTF8_BOM, buf.subarray(offset)]));
  return true;
}

function resolveRuleTargets() {
  const targetSet = new Set(CANONICAL_RULES);
  if (!fs.existsSync(GLOBAL_RULES_DIR)) {
    return Array.from(targetSet).sort();
  }
  const globalEntries = fs.readdirSync(GLOBAL_RULES_DIR, { withFileTypes: true });
  for (const entry of globalEntries) {
    if (entry.isFile() && entry.name.endsWith('.md')) {
      targetSet.add(entry.name);
    }
  }
  return Array.from(targetSet).sort();
}

function checkLegacyAndStrayEntries(expectedFiles) {
  let failures = 0;
  for (const legacyName of LEGACY_ENTRIES) {
    if (fs.existsSync(path.join(LOCAL_RULES_DIR, legacyName))) {
      console.error(`❌ Forbidden legacy rule artifact present: ${legacyName}`);
      failures++;
    }
  }

  const expectedSet = new Set(expectedFiles);
  const entries = fs.readdirSync(LOCAL_RULES_DIR, { withFileTypes: true });
  for (const entry of entries) {
    if (LEGACY_ENTRIES.includes(entry.name)) {
      continue;
    }
    if (entry.isDirectory()) {
      console.error(`❌ Unexpected subdirectory in .agents/rules/: ${entry.name}`);
      failures++;
    } else if (!expectedSet.has(entry.name)) {
      console.error(`❌ Stray non-canonical file in .agents/rules/: ${entry.name}`);
      failures++;
    }
  }
  return failures;
}

function ensureParity(localPath, globalPath, fileName) {
  let localHash = computeMD5(localPath);
  const globalHash = computeMD5(globalPath);
  if (localHash !== globalHash && isFixMode) {
    fs.copyFileSync(globalPath, localPath);
    localHash = computeMD5(localPath);
    console.log(`🔧 Repaired parity for: ${fileName}`);
  }
  if (localHash !== globalHash) {
    console.error(`❌ Parity failure: ${fileName} (local=${localHash}, global=${globalHash})`);
    return 1;
  }
  return 0;
}

function checkFileSize(localPath, fileName) {
  const { size } = fs.statSync(localPath);
  if (size > HARD_LIMIT) {
    console.error(`❌ Exceeds 24 KB ceiling: ${fileName} (${size} bytes)`);
    return 1;
  }
  if (size > RECOM_LIMIT) {
    console.warn(`⚠️  Above 20 KB recommended target: ${fileName} (${size} bytes)`);
  }
  return 0;
}

function checkFenceBalance(content) {
  const fences = content.match(/^```/gm);
  return !fences || fences.length % 2 === 0;
}

function checkContentIntegrity(localPath, fileName) {
  let failures = 0;
  const rawContent = fs.readFileSync(localPath, 'utf8');
  const content = rawContent.startsWith('\uFEFF') ? rawContent.slice(1) : rawContent;
  if (!checkFenceBalance(content)) {
    console.error(`❌ Unbalanced code fences: ${fileName}`);
    failures++;
  }
  if (DEVANAGARI_RE.test(content)) {
    console.error(`❌ Non-English (Devanagari) characters detected: ${fileName}`);
    failures++;
  }
  return failures;
}

function validateRuleFile(fileName) {
  const localPath = path.join(LOCAL_RULES_DIR, fileName);
  const globalPath = path.join(GLOBAL_RULES_DIR, fileName);
  if (!fs.existsSync(globalPath)) {
    console.error(`❌ Missing global SSOT rule file: ${fileName}`);
    return 1;
  }
  if (!fs.existsSync(localPath)) {
    if (!isFixMode) {
      console.error(`❌ Missing local rule file: ${fileName}`);
      return 1;
    }
    fs.copyFileSync(globalPath, localPath);
    console.log(`🔧 Created missing local rule: ${fileName}`);
  }

  let failures = ensureParity(localPath, globalPath, fileName);
  if (!verifySingleBOM(localPath, isFixMode)) {
    console.error(`❌ Invalid UTF-8 BOM (missing or double BOM): ${fileName}`);
    failures++;
  }
  failures += checkFileSize(localPath, fileName);
  failures += checkContentIntegrity(localPath, fileName);
  return failures;
}

function printBanner() {
  console.log('='.repeat(80));
  console.log('🛡️  SMART SHUTDOWN — RULES HEALTH & INTEGRITY SENTINEL');
  console.log('='.repeat(80));
  console.log(`Global Path : ${GLOBAL_RULES_DIR}`);
  console.log(`Local Path  : ${LOCAL_RULES_DIR}\n`);
}

function runHealthChecks() {
  printBanner();
  if (!fs.existsSync(LOCAL_RULES_DIR)) {
    console.error(`❌ Local rules directory missing: ${LOCAL_RULES_DIR}`);
    process.exit(1);
  }

  const files = resolveRuleTargets();
  let failures = checkLegacyAndStrayEntries(files);
  for (const fileName of files) {
    failures += validateRuleFile(fileName);
  }
  return { total: files.length, failures };
}

function main() {
  const { total, failures } = runHealthChecks();
  console.log('\n' + '-'.repeat(80));
  if (failures === 0) {
    console.log(`✅ All ${total} rules passed health checks (100% parity, single BOM, pure English, within headroom)`);
    console.log('='.repeat(80));
    process.exit(0);
  }
  console.error(`💥 ${failures} rule health check failure(s) detected!`);
  console.log('='.repeat(80));
  process.exit(1);
}

main();
