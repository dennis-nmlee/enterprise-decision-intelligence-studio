# Release operations

The static origin, GitHub branch and default branch are separate release decisions. No deployment requires changing main. Keep reviewer input in the browser.

## Release package

From a clean checkout after the acceptance commands, use an empty directory.

```sh
python qa/package.py ../edis-static
```

This copies exactly six application files, a captioned video, SRT, video player and Apache licence. Never serve the repository root, server data, local environment, evidence logs or Git metadata. Bump the service worker cache revision on every application change. Serve HTTPS with JavaScript, CSS and MP4 media types and a same-directory origin for all assets. Reject a host that prompts for identity. The video is separate from the initial page load.

## GitHub Pages option

On the public repository, enable Pages from a dedicated static publication branch root if an administrator elects to move hosting. Use a **new** branch with no history of server files and publish just the package above. Verify branch availability and repository ownership first. Do not overwrite an existing Pages branch or change main. The following uses an explicit empty expected lease to prevent overwriting an existing destination.

```sh
origin=$(git remote get-url origin)
python qa/package.py ../edis-pages
git -C ../edis-pages init -b edis-pages
git -C ../edis-pages add --all
git -C ../edis-pages commit -m 'Publish verified EDIS static build'
git -C ../edis-pages push "$origin" HEAD:refs/heads/edis-pages --force-with-lease=refs/heads/edis-pages:
```

Select edis-pages and the root in Settings → Pages. After the first build use the actual URL reported by GitHub. Verify anonymous load at the repository subpath, English and Chinese, a real edit and reset, and the video before changing any portfolio link. The GitHub CI definition tests code but never deploys or merges.

## Transferring the development history

When working from a handoff bundle, verify the refs and history locally before pushing. The GitHub connection must have access to that repository's contents and workflow files. Keep the existing main branch intact.

```sh
git clone -b edis-v2 EDIS-v2.bundle edis-review
cd edis-review
git fsck --full
git merge-base --is-ancestor 6057ff179f56e8568a41a67b6b633536ed880575 HEAD
git log --oneline 6057ff1..HEAD
git remote add github https://github.com/dennis-nmlee/enterprise-decision-intelligence-studio.git
git push github HEAD:refs/heads/edis-v2
```

If the destination has moved, inspect the change before reconciling it. Never force-push main.
