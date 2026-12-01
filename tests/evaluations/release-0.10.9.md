# Novel Creator 0.10.9 release evidence

Published on PyPI on **2026-12-01**. The remote annotated tag `v0.10.9` has
object `a184a9230fbecbec8befa9e3e031387ae45e872a` and points to qualified source
`71ba9bdff45ddb3869abba86f2e4a548d773b09f`.
[Tagged source](https://github.com/bjarkig82/novel-creator/tree/v0.10.9) ·
[Release notes](../../docs/releases/0.10.9.md)

## Qualification

Candidate run `46678688438`, attempt `2`, produced immutable artifact
`15518755664`. Full Linux and Windows qualification passed. Both suites ran
746 tests, with five skips on Linux and one on Windows. The runners installed
the audiobook extra for the mocked narration tests.
[Candidate run](https://github.com/bjarkig82/novel-creator/actions/runs/46678688438/attempts/2) ·
[Linux job](https://github.com/bjarkig82/novel-creator/actions/runs/46678688438/job/142848924393) ·
[Windows job](https://github.com/bjarkig82/novel-creator/actions/runs/46678688438/job/142848924695)

An earlier Windows job hit the two-hour limit during the full suite. The
workflow increased the Windows limit to three hours and kept every check.
The next run reached the end of the suite with one recovery-fixture error
during preview. The full unchanged rerun passed.
[Timed-out run](https://github.com/bjarkig82/novel-creator/actions/runs/46655703796) ·
[Recovery-fixture error](https://github.com/bjarkig82/novel-creator/actions/runs/46678688438/job/142753910971)

Supplemental checks used the published 0.10.8 wheel to create disposable books.
The wheel and source builds passed legacy framework and notebook upgrades,
including project-managed and plugin-managed skills. The carry-forward check
preserved customized guide bytes, history and staging in all six host and
skill-source layouts with each candidate distribution. The rerun's wheel and
source archives contained the same file bytes as the locally checked candidate.

## Publication

The protected upload and both named public installation checks passed in run
`46731681907`. The initial Windows check started before its PyPI index listed
0.10.9. The retried Windows check installed the public version and verified
the selected archive hash.
[Publish job](https://github.com/bjarkig82/novel-creator/actions/runs/46731681907/job/142944473949) ·
[Public Linux job](https://github.com/bjarkig82/novel-creator/actions/runs/46731681907/job/142956640765) ·
[Public Windows retry](https://github.com/bjarkig82/novel-creator/actions/runs/46731681907/job/143004936912)

Independent downloads from PyPI matched the qualified archives byte for byte.
[PyPI files](https://pypi.org/project/novel-creator/0.10.9/#files)

| Distribution | SHA-256 | Bytes | PyPI upload time (UTC) |
| --- | --- | ---: | --- |
| `novel_creator-0.10.9-py3-none-any.whl` | `d434b305821010ebcb656383707586b5c441be3981973429e23e1f40db7985dc` | 348777 | 2026-12-01T20:12:30.446994Z |
| `novel_creator-0.10.9.tar.gz` | `537d147e113b7e4d3dd1a39e84cbe09cdb2f9a26a09a69fed92e31bbd17e604c` | 304799 | 2026-12-01T20:12:31.928565Z |

Native host discovery, live speech, and host reload remain unverified.
