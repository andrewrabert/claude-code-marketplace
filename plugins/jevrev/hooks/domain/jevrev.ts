import type { WriteScan } from './agents/edit.ts'
import type { FindingIndex, Reason, ReviewTarget, Verdict } from './agents/review.ts'
import type { Workspace } from './files.ts'

// The path jevrev's --review takes: the file a scan writes its findings to,
// and every later command reads and records verdicts in.
export class ReviewFile {
  private constructor(private readonly path: string) {}

  static in(workspace: Workspace, name: string): ReviewFile {
    return new ReviewFile(`${workspace}/${name}`)
  }

  toString(): string {
    return this.path
  }
}

// The directory jevrev's --checkout writes the scanned tree into.
export class Checkout {
  private constructor(private readonly path: string) {}

  static in(workspace: Workspace, name: string): Checkout {
    return new Checkout(`${workspace}/${name}`)
  }

  toString(): string {
    return this.path
  }
}

// What one jevrev scan reviews: a review's target, or a file an edit wrote.
export type ScanScope = ReviewTarget | WriteScan

export interface Jevrev {
  // Whether the scan found anything; given `checkout`, the scanned tree is written there too.
  scan(file: ReviewFile, scope: ScanScope, checkout?: Checkout): Promise<boolean>
  // The findings without a verdict, one JSON line each: index, file, start, end, flags, violation and accepted.
  pending(file: ReviewFile): Promise<string>
  record(file: ReviewFile, verdict: Verdict, index: FindingIndex, reason: Reason): Promise<string>
  submitToPullRequest(file: ReviewFile): Promise<string>
  report(file: ReviewFile): Promise<string>
}
