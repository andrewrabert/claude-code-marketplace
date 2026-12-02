import type { CommitId, GithubRepo, PullRequestNumber } from '../github.ts'
import type { Diff, Revision } from '../git.ts'
import type { AbsolutePath, Directory, Workspace } from '../files.ts'
import { Checkout, ReviewFile } from '../jevrev.ts'
import { Refusal } from '../refusal.ts'
import { REVIEW_AGENT } from '../session.ts'

export type Verdict = 'confirm' | 'reject'

// A finding's place in its review, as the scan numbered it.
export class FindingIndex {
  private constructor(private readonly index: number) {}

  static parse(value: unknown): FindingIndex {
    if (typeof value !== 'number' || !Number.isInteger(value) || value < 1) {
      throw new Refusal('index must be a positive integer.')
    }
    return new FindingIndex(value)
  }

  toString(): string {
    return String(this.index)
  }
}

// Why an agent judged a finding as it did, or why it cancelled its review.
export class Reason {
  private constructor(private readonly text: string) {}

  static parse(value: unknown): Reason {
    if (typeof value !== 'string' || value === '') {
      throw new Refusal('reason must be a non-empty string.')
    }
    return new Reason(value)
  }

  toString(): string {
    return this.text
  }
}

// A tool of the review's read-only sandbox, by the name the sandbox script gives it.
export type SourceTool = 'read' | 'grep' | 'glob'

// A sandbox tool call's arguments, which the sandbox checks itself.
export type SourceArguments = Readonly<Record<string, unknown>>

// Runs a review agent's tool calls in a sandbox that mounts its checkout read-only.
export interface Sandbox {
  run(checkout: Checkout, tool: SourceTool, args: SourceArguments): Promise<string>
}

// What a jevrev:review input asks for, before its git dir and pull request are looked up.
export type ReviewRequest =
  | { readonly kind: 'github'; readonly repo: GithubRepo; readonly pr: PullRequestNumber }
  | { readonly kind: 'local'; readonly gitDir: AbsolutePath; readonly diff: Diff }
  | { readonly kind: 'local-full'; readonly gitDir: AbsolutePath; readonly head: Revision }

// What a review audits, once its git dir and pull request are looked up.
export type ReviewTarget =
  | { readonly kind: 'github'; readonly repo: GithubRepo; readonly pr: PullRequestNumber; readonly head: CommitId }
  | { readonly kind: 'local'; readonly dir: Directory; readonly diff: Diff }
  | { readonly kind: 'local-full'; readonly dir: Directory; readonly head: Revision }

export const gitDirIsNotADirectory = (): Refusal => new Refusal('git_dir is not a directory')

export const notACommit = (rev: Revision, dir: Directory): Refusal => new Refusal(`${rev} is not a commit of ${dir}`)

const END_TURN = 'End your turn and reply with only "Done".'

export const COMPLETE_REPLY = END_TURN

const NO_FINDINGS_BRIEF = `There are no findings. ${END_TURN}`

export const FAILED_BRIEF = `The review failed. ${END_TURN}`

export const DUPLICATE_REVIEW_REFUSAL = 'a review of this input is already running'

const UNFINISHED_OUTCOME = `${REVIEW_AGENT} ended without finishing its review; nothing was posted.`

type Phase =
  | { readonly name: 'judging' }
  | { readonly name: 'finished'; readonly report: string; readonly postedUrl: string | undefined }
  | { readonly name: 'cancelled'; readonly reason: string }

// A jevrev:review agent's task, scanned as the agent starts. Its caller reads
// its outcome as the completion notification's result, in place of anything
// the agent says.
export class Review {
  readonly kind = 'review'
  readonly file: ReviewFile
  // The scanned tree, which the agent's sandbox mounts read-only.
  readonly checkout: Checkout
  private phase: Phase = { name: 'judging' }

  constructor(
    readonly target: ReviewTarget,
    readonly workspace: Workspace,
  ) {
    this.file = ReviewFile.in(workspace, 'review.redb')
    this.checkout = Checkout.in(workspace, 'tree')
  }

  get postsToPullRequest(): boolean {
    return this.target.kind === 'github'
  }

  // The findings without a verdict, as jevrev prints them; empty when the scan found nothing.
  brief(pending: string): string {
    return pending === '' ? NO_FINDINGS_BRIEF : pending
  }

  ensureOpen(): void {
    if (this.phase.name !== 'judging') {
      throw new Refusal(`The review is complete. ${END_TURN}`)
    }
  }

  finish(report: string, postedUrl: string | undefined): void {
    this.ensureOpen()
    this.phase = { name: 'finished', report, postedUrl }
  }

  // A finish that fails ends the review too.
  cancel(reason: string): void {
    this.ensureOpen()
    this.phase = { name: 'cancelled', reason }
  }

  callerResult(): { readonly text: string; readonly isError: boolean } {
    const phase = this.phase
    switch (phase.name) {
      case 'finished':
        return {
          text: phase.postedUrl === undefined ? phase.report : `${phase.report}\n\nPosted: ${phase.postedUrl}`,
          isError: false,
        }
      case 'cancelled':
        return { text: `${REVIEW_AGENT} could not finish its review; nothing was posted: ${phase.reason}`, isError: true }
      case 'judging':
        return { text: UNFINISHED_OUTCOME, isError: true }
    }
  }
}
