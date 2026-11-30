# Image gate handoff

Every image a visual step produces goes to hosted Jev image before it can sit in an approval packet. This meta never uploads an image anywhere.

## The file

The rendered file on disk, its pixel size from tools/check-aspect.sh, its sha256, the brief it was made from and the draft id it belongs to.

## Two questions

1. Does the image fit the post and its lane register?
2. Is the image free of likeness violations, forbidden tropes and text errors?

## A diagnostic never decides

Local checks such as aspect ratio and alt-text length are diagnostics. They can hold an image, but a passing diagnostic never stands in for the hosted Jev image answer. If hosted Jev does not answer, the image check is DEFERRED and the draft is held, as gates/DEFERRED.md describes.
