import type { EngineInterface } from 'claude-code'

import type { Sandbox } from '../domain/agents/review.ts'
import { Refusal } from '../domain/refusal.ts'
import { MAX_RUN } from './shell.ts'

// Each call runs scripts/jevrev-source.py once, which exits 1 with the reason on stderr when the call fails.
export function sandbox($: EngineInterface): Sandbox {
  return {
    run: async (checkout, tool, args) => {
      const ran = await $.process.run([`${$.plugin.root}/scripts/jevrev-source.py`, `${checkout}`, tool], {
        ...MAX_RUN,
        stdin: JSON.stringify(args),
      })
      if (ran.exitCode !== 0) {
        throw new Refusal(ran.stderr.trim() || `jevrev-source.py exited with ${ran.exitCode}.`)
      }
      return ran.stdout
    },
  }
}
