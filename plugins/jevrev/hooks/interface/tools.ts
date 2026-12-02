import type { ToolSpec } from 'claude-code'

import { EDIT_AGENT, PLUGIN, REVIEW_AGENT } from '../domain/session.ts'

export const TOOL_PREFIX = `mcp__${PLUGIN}__`

export const TOOL_PATTERN = new RegExp(`^${TOOL_PREFIX}`)

// The keys of a tool.call input that are not the tool's arguments.
export const ENVELOPE_KEYS: ReadonlySet<string> = new Set(['tool', 'tool_use_id', 'agentId', 'requestMeta'])

const VERDICT_SCHEMA = {
  type: 'object',
  properties: { index: { type: 'integer', minimum: 1 }, reason: { type: 'string' } },
  required: ['index', 'reason'],
}

const BASH_SCHEMA = {
  type: 'object',
  properties: { command: { type: 'string' }, description: { type: 'string' } },
  required: ['command', 'description'],
}

const READ_SCHEMA = {
  type: 'object',
  properties: {
    file_path: { type: 'string' },
    limit: { type: ['integer', 'null'], minimum: 0 },
    offset: { type: ['integer', 'null'], minimum: 0 },
  },
  required: ['file_path'],
}

// The review agent's sandbox tools, after Claude Code's Read, Grep and Glob:
// each call runs scripts/jevrev-bash.py once with the scanned tree mounted
// read-only at /repo.
export const REVIEW_TOOLS: readonly ToolSpec[] = [
  {
    name: 'read_source',
    description:
      'Read a text file of /repo, the scanned source, with numbered lines. The path must be absolute, such as ' +
      '/repo/src/main.rs. Use offset and limit to select a range of lines. Symlinks are not followed.',
    inputSchema: READ_SCHEMA,
  },
  {
    name: 'grep_source',
    description:
      'Search the files of /repo, the scanned source, with ripgrep. pattern is a regular expression. path is a ' +
      'file or directory to search, /repo by default; glob filters files, such as "*.rs". output_mode is ' +
      '"files_with_matches" (default), "content" (matching lines; -n, -A, -B and -C apply) or "count". ' +
      'head_limit keeps the first N lines. Symlinks are not followed.',
    inputSchema: {
      type: 'object',
      properties: {
        pattern: { type: 'string' },
        path: { type: 'string' },
        glob: { type: 'string' },
        output_mode: { type: 'string', enum: ['content', 'files_with_matches', 'count'] },
        '-i': { type: 'boolean' },
        '-n': { type: 'boolean' },
        '-A': { type: 'integer', minimum: 0 },
        '-B': { type: 'integer', minimum: 0 },
        '-C': { type: 'integer', minimum: 0 },
        head_limit: { type: 'integer', minimum: 0 },
      },
      required: ['pattern'],
    },
  },
  {
    name: 'glob_source',
    description:
      'List the files of /repo, the scanned source, whose paths match a glob pattern, such as "**/*.rs", most ' +
      'recently modified first. path is the directory to match from, /repo by default.',
    inputSchema: {
      type: 'object',
      properties: { pattern: { type: 'string' }, path: { type: 'string' } },
      required: ['pattern'],
    },
  },
  { name: 'confirm_finding', description: 'Confirm a finding.', inputSchema: VERDICT_SCHEMA },
  { name: 'reject_finding', description: 'Reject a finding.', inputSchema: VERDICT_SCHEMA },
  { name: 'finish', description: 'Finish the review.', inputSchema: { type: 'object', properties: {} } },
]

// The edit agent's sandbox tools: each call runs scripts/jevrev-bash.py once.
export const EDIT_TOOLS: readonly ToolSpec[] = [
  {
    name: 'bash',
    description:
      'Run a shell command. Standard output and standard error are returned together, followed by the exit ' +
      'code when it is nonzero. Each call starts a new shell: the working directory and variables do not carry ' +
      'over. /tmp is your own and keeps its files.',
    inputSchema: BASH_SCHEMA,
  },
  {
    name: 'read',
    description: 'Read a text file with numbered lines. The path must be absolute. Use offset and limit to select a range of lines.',
    inputSchema: READ_SCHEMA,
  },
  {
    name: 'write',
    description:
      'Write a text file. The path must be absolute, and missing parent directories are created. The result ' +
      "carries jev's review of the file's changes.",
    inputSchema: {
      type: 'object',
      properties: { content: { type: 'string' }, file_path: { type: 'string' } },
      required: ['file_path', 'content'],
    },
  },
  {
    name: 'edit',
    description:
      'Replace exact text in a file. By default the old text must occur exactly once; set replace_all to ' +
      "replace every occurrence. The result carries jev's review of the file's changes.",
    inputSchema: {
      type: 'object',
      properties: {
        file_path: { type: 'string' },
        new_string: { type: 'string' },
        old_string: { type: 'string' },
        replace_all: { default: false, type: 'boolean' },
      },
      required: ['file_path', 'old_string', 'new_string'],
    },
  },
]

export const REVIEW_TOOL_NAMES: ReadonlySet<string> = new Set(REVIEW_TOOLS.map(tool => tool.name))

export const EDIT_TOOL_NAMES: ReadonlySet<string> = new Set(EDIT_TOOLS.map(tool => tool.name))

// The agent type whose tasks a tool serves.
export const ownerOf = (name: string): string => (REVIEW_TOOL_NAMES.has(name) ? REVIEW_AGENT : EDIT_AGENT)
