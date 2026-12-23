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

## Development branch

Use [edis-v2](https://github.com/dennis-nmlee/enterprise-decision-intelligence-studio/tree/edis-v2) for review. The original main branch is preserved. Deployments here used a static HTTPS origin while GitHub authorization was being resolved. The loader and application use relative paths and the acceptance harness serves the site below a nested path.
