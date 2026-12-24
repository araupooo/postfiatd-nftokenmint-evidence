# Postfiatd NFTokenMint evidence pack

NFTokenMint transactor rules at a pinned commit: transaction
format (type 25, taxon required, optional transfer fee,
issuer, URI, and sell-offer fields), dual feature gate
(featureNonFungibleTokensV1, plus featureNFTokenMintOffer
when offer fields are present), rules-dependent flag mask
(burnable/only-XRP/transferable always; trust-line and
mutable by amendment), default base fee, ltNFTOKEN_PAGE
and ltNFTOKEN_OFFER objects, preflight transfer-fee bound
(50000), fee/transferable coupling, issuer-self and URI
length rules, shared sell-offer preflight, preclaim
authorized-minter, expiry, trust-line/frozen/destination
checks, apply serial allocation (pre-remint count and
fixNFTokenRemint first-sequence schemes with overflow
rejections), token-ID packing with ciphered taxon, page
creation/reuse/split owner-count deltas, optional sell
offer creation, reserve only on owner-count growth, and
result codes.
Evidence: `evidence/2026-12-25-nftokenmint/` (REPORT.md,
INDEX.md, harness/model.py, scripts/verify-upstream-pin.sh,
unedited logs, MANIFEST.sha256, clean-clone transcript
archived in repo; the clean-clone check also runs in
CI). CI: harness, upstream pin, manifest, tamper
detection, clean clone; separate tamper-abort
expected-failure workflow. `ci-evidence.md` at the
repository root archives the verification evidence for
this pack: harness result and digest, manifest and
tamper checks, and clean-clone evidence.
