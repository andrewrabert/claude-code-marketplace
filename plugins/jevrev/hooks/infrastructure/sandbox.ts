import type { EngineInterface } from 'claude-code'

import type { Sandbox } from '../domain/agents/edit.ts'
import { Refusal } from '../domain/refusal.ts'
import { MAX_RUN } from './shell.ts'

// Each call runs scripts/jevrev-bash.py once, which exits 1 with the reason on stderr when the call fails.
export function sandbox($: EngineInterface): Sandbox {
  const call = async (mounts: readonly string[], tool: string, args: unknown): Promise<string> => {
    const ran = await $.process.run([`${$.plugin.root}/scripts/jevrev-bash.py`, ...mounts, tool], {
      ...MAX_RUN,
      stdin: JSON.stringify(args),
    })
    if (ran.exitCode !== 0) {
      throw new Refusal(ran.stderr.trim() || `jevrev-bash.py exited with ${ran.exitCode}.`)
    }
    return ran.stdout
  }
  return {
    run: (scope, workspace, tool, args) =>
      call([...scope.roots.flatMap(root => ['--root', `${root}`]), '--tmp', `${workspace}`], tool, args),
    source: (checkout, tool, args) => call(['--source', `${checkout}`], tool, args),
  }
}
