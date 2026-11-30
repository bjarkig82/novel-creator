# Novel Creator 0.10.8 release evidence

Published on PyPI on **2026-11-30**. The remote annotated tag `v0.10.8` has object
`8bd23e24dbeb339a49c26ba400e3d8aa2f4717d5` and points to qualified source
`8e8b42a5c6abbf2b9277f51a3fdd5f22b0738c16`.
[Tagged source](https://github.com/bjarkig82/novel-creator/tree/v0.10.8) ·
[Release notes](../../docs/releases/0.10.8.md)

## Qualification

Candidate run `46428280516`, attempt `1`, produced immutable artifact
`15382971636`. Full Linux and Windows qualification passed. Both suites ran
728 tests, with 17 skips on Linux and 13 on Windows.
[Candidate run](https://github.com/bjarkig82/novel-creator/actions/runs/46428280516/attempts/1) ·
[Linux job](https://github.com/bjarkig82/novel-creator/actions/runs/46428280516/job/141881126138) ·
[Windows job](https://github.com/bjarkig82/novel-creator/actions/runs/46428280516/job/141881126327)

Supplemental checks of local wheel and source builds covered audiobook setup in
28 disposable new and 0.10.7 book cases per artifact. This included both legacy
languages and all 12 notebook layouts. Each installed build produced four
decodable MP3s with mocked OpenAI responses. Automatic debugging upgrades from
0.10.7 passed in all 12 notebook layouts and a pinned legacy fixture with each
artifact. The tests checked preservation of writer data and unrelated staging.

## Publication

The protected upload and both named public installation checks passed in run
`46445191385`, attempt `1`.
[Publish run](https://github.com/bjarkig82/novel-creator/actions/runs/46445191385/attempts/1) ·
[Upload job](https://github.com/bjarkig82/novel-creator/actions/runs/46445191385/job/141940660083) ·
[Public Linux job](https://github.com/bjarkig82/novel-creator/actions/runs/46445191385/job/141956286412) ·
[Public Windows job](https://github.com/bjarkig82/novel-creator/actions/runs/46445191385/job/141956286510)

Independent PyPI downloads matched the qualified candidate by SHA-256 and size.
An isolated install of the published audiobook extra passed 28 setup and
upgrade cases and produced four decodable MP3s with mocked OpenAI responses.
[PyPI distributions](https://pypi.org/project/novel-creator/0.10.8/#files)

| Distribution | SHA-256 | Bytes | PyPI upload time (UTC) |
| --- | --- | ---: | --- |
| `novel_creator-0.10.8-py3-none-any.whl` | `35d144c8f196fd90e60917cc7557cd6e3e41f0dad113385dc88627b402c219e3` | 339837 | 2026-11-30T15:22:45.776592Z |
| `novel_creator-0.10.8.tar.gz` | `6a3893f74ea80256fbc65540677d714a66ffa1e4b82777cd95353ded822db678` | 296115 | 2026-11-30T15:22:47.426540Z |

Live OpenAI synthesis, native chat invocation and host instruction reload
remain unverified.
