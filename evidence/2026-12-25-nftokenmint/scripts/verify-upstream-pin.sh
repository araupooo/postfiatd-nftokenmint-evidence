#!/usr/bin/env bash
# Fetch postfiatd at the pinned commit, verify HEAD, and grep anchor
# symbols as spot checks. The greps are anchors only: they do not
# verify every line cited in REPORT.md.
set -euo pipefail
PIN=0085a1ff885d6a446369cf73a4430f75af22be55
WORK="$(mktemp -d)"
git init -q "$WORK"
cd "$WORK"
git remote add origin https://github.com/postfiatorg/postfiatd.git
git fetch -q --depth 1 origin "$PIN"
git checkout -q FETCH_HEAD
HEAD_SHA="$(git rev-parse HEAD)"
echo "$HEAD_SHA"
test "$HEAD_SHA" = "$PIN"
echo "PIN VERIFIED: HEAD == $PIN"
grep -n "NFTokenMint::checkExtraFeatures" src/xrpld/app/tx/detail/NFTokenMint.cpp
grep -n "NFTokenMint::getFlagsMask" src/xrpld/app/tx/detail/NFTokenMint.cpp
grep -n "NFTokenMint::preflight" src/xrpld/app/tx/detail/NFTokenMint.cpp
grep -n "NFTokenMint::createNFTokenID" src/xrpld/app/tx/detail/NFTokenMint.cpp
grep -n "NFTokenMint::preclaim" src/xrpld/app/tx/detail/NFTokenMint.cpp
grep -n "NFTokenMint::doApply" src/xrpld/app/tx/detail/NFTokenMint.cpp
grep -n "TRANSACTION(ttNFTOKEN_MINT, 25, NFTokenMint," include/xrpl/protocol/detail/transactions.macro
grep -n "maxTransferFee = 50000" include/xrpl/protocol/Protocol.h
grep -n "maxTokenURILength = 256" include/xrpl/protocol/Protocol.h
grep -n "tecNO_SUITABLE_NFTOKEN_PAGE = 155" include/xrpl/protocol/TER.h
grep -n "return ctx.rules.enabled(featureNFTokenMintOffer) || !hasOfferFields(ctx);" src/xrpld/app/tx/detail/NFTokenMint.cpp
grep -n "LEDGER_ENTRY(ltNFTOKEN_PAGE, 0x0050, NFTokenPage, nft_page," include/xrpl/protocol/detail/ledger_entries.macro
echo "UPSTREAM PIN CHECK PASS"
