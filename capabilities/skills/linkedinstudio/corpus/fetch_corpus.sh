#!/bin/sh
# Downloads the 1000-post corpus (10 shards) from the private GitHub release asset into corpus/shards/.
set -e; cd "$(dirname "$0")/.."
[ -f corpus/shards/posts_09.json ] && exit 0
gh release download corpus-v1 -R mrodgersjs-web/rig-linkedin-studio-luca -p linkedinstudio-corpus-v1.tgz -O /tmp/lsc.tgz --clobber
tar xzf /tmp/lsc.tgz
