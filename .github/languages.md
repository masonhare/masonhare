# How I count code on my profile

The card answers one question. Of the source lines added in commits GitHub
attributes to me, what share belongs to each language?

## What counts

- The [scanner](./refresh_languages.py) discovers repositories each time it runs.
  It pages through the [authenticated repository list](https://docs.github.com/en/rest/repos/repos#list-repositories-for-the-authenticated-user)
  for owned and shared projects. Recent contributions and yearly history add
  public projects. A hidden entry in those feeds cannot grant access or remove
  a repository from the authenticated list. It includes forks and the
  scripts behind this profile. It doesn't use a project allowlist.
- It reads the history reachable from pushed branch heads. For each distinct
  author address, it checks the [GitHub account linked to the Git author](https://docs.github.com/en/graphql/reference/git#gitactor)
  on a representative commit. The person who pushed the branch or merged a
  pull request may be different. Unlinked addresses and co-author trailers alone
  don't establish primary authorship.
- The [counter](./authorship.py) deduplicates commit IDs across branches and
  repositories. It skips merge commits so a merge doesn't repeat its parents'
  additions. Git's [numstat](https://git-scm.com/docs/git-diff-tree) counts
  additions, including comments and blank lines. A recognized rename with no
  changes adds zero lines. Later rewrites can add lines again. A squash or
  cherry-pick with a new ID can count separately.
- The [file rules](./languages.json) use names, extensions and language groups
  adapted from [GitHub Linguist](./linguist-LICENSE.txt). For example, TSX
  counts toward TypeScript. SQL is included. Jupyter notebooks contribute only
  code cell additions under the declared kernel language, when recognized.
  Binary files, unrecognized formats, datasets and many common dependency and
  generated paths are excluded. Filename rules can misclassify ambiguous extensions and can't
  reliably identify pasted or generated code in an ordinary source file.
- Each language's additions are divided by the total across the full scan.
  The [chart](./insights.py) distributes rounding differences to show 100.00%.
  If there are more than 16 languages, the smallest shares are grouped as Other.

This measures historical additions. Deleted branches with no remaining reachable
commits, local-only work and repositories the scanner cannot access are outside
its scope. It doesn't measure how much code remains today or individual effort.

## Refresh and privacy

The [profile workflow](./workflows/calendar.yml) uses temporary bare Git
repositories on a GitHub-hosted runner. It downloads source revisions for the
selected changes without checking projects out or executing their code.
Only the aggregate card goes into Git. No private names, filenames, addresses,
commit IDs, patches or per-project totals are included in the graphic, workflow
logs, exported artifacts or caches.

The profile's built-in workflow token can only access its own private resources.
For automatic language updates, the scanner uses an Actions secret named
`LANGUAGE_READ_TOKEN`. It needs a [fine-grained personal access token](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/managing-your-personal-access-tokens)
for the account owner, with **All repositories** and **Contents · Read-only**.
That selection includes future personal projects. Private repositories belonging
to a different owner require separate authorized access. Additional approved
read-only tokens for the same user can go on separate lines in the secret.

If the secret is missing, the workflow keeps the last dated card. A failed
scan also preserves the card and flags the run after the other graphics refresh.
The error reports the failed operation and a general category. API responses
and Git errors stay out of public logs because they can contain private paths.
The date is in Pacific time. An expired token must be renewed. The scanner can
only see repositories GitHub returns for its permissions.

Run the offline tests with `python -B -m unittest discover -s .github`.
They use synthetic data and a temporary Git repository.
