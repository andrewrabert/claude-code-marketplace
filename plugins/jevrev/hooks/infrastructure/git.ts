import type { EngineInterface } from 'claude-code'

import type { GitRepositories } from '../domain/git.ts'
import { Refusal } from '../domain/refusal.ts'
import { output, sh } from './shell.ts'

export function gitRepositories($: EngineInterface): GitRepositories {
  return {
    isCommit: async (dir, rev) =>
      (await sh($, 'cd -- "$1" && git rev-parse --verify --quiet "$2^{commit}"', [`${dir}`, `${rev}`])).exitCode === 0,
    hasHead: async dir => (await sh($, 'cd -- "$1" && git rev-parse --verify --quiet HEAD', [`${dir}`])).exitCode === 0,
    prefix: async dir => {
      const run = await sh($, 'cd -- "$1" && git rev-parse --show-prefix', [`${dir}`])
      if (run.exitCode !== 0) {
        throw new Refusal(`git rev-parse --show-prefix failed in ${dir}: ${output(run)}`)
      }
      return run.stdout.replace(/\n$/, '')
    },
  }
}
