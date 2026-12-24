# Postfiatd NFTokenMint evidence pack

Pinned postfiatd `0085a1ff885d6a446369cf73a4430f75af22be55`. [FAKTA] Every source claim below
was read at that commit in a local checkout and cited by
file and line. [ANALISIS] The harness is a synthetic branch
model of those citations; it does not execute postfiatd.
[ESTIMASI] No live-network quantities are estimated.

Paths: transactors `src/xrpld/app/tx/detail/`, protocol
`include/xrpl/protocol/`. NFTokenMint.cpp/.h,
NFTokenUtils.cpp/.h, and Transactor.cpp/.h are
transactor-detail files unless pathed.

## A1. Transactor, format, flags, feature gate

[FAKTA] `ttNFTOKEN_MINT` is transaction type 25, delegatable,
gated on `featureNonFungibleTokensV1`, marked
`changeNFTCounts`, with `sfNFTokenTaxon` required and
`sfTransferFee`, `sfIssuer`, `sfURI`, `sfAmount`,
`sfDestination`, `sfExpiration` optional
(`include/xrpl/protocol/detail/transactions.macro:335-348`).
The class derives from `Transactor`, uses a `Normal`
consequences factory, and declares `checkExtraFeatures`,
`getFlagsMask`, `preflight`, `preclaim`, `doApply`, and a
public `createNFTokenID` for unit tests
(`NFTokenMint.h:30-62`). It declares no `calculateBaseFee`
override, so the base fee is the generic
`base + signerCount * base` (`Transactor.cpp:331-348`).
[FAKTA] Gate order in `invokePreflight`: transaction-type
feature, then `checkExtraFeatures`, then flag-mask
preflight, then `T::preflight` (`Transactor.h:412-431`).
`checkExtraFeatures` passes only when
`featureNFTokenMintOffer` is enabled or none of
`sfAmount`/`sfDestination`/`sfExpiration` is present
(`NFTokenMint.cpp:41-53`); otherwise the result is
`temDISABLED` before any field-level preflight. A plain
mint therefore needs only `featureNonFungibleTokensV1`,
while a mint carrying any offer field additionally needs
`featureNFTokenMintOffer`.
[FAKTA] Mint flags: `tfBurnable` 0x1, `tfOnlyXRP` 0x2,
`tfTrustLine` 0x4, `tfTransferable` 0x8, `tfMutable` 0x10
(`include/xrpl/protocol/TxFlags.h:139-143`), mirroring the
token-ID flag bits `flagBurnable`/`flagOnlyXRP`/
`flagCreateTrustLines`/`flagTransferable`/`flagMutable`
(`include/xrpl/protocol/nft.h:53-57`). The allowed mask
always includes universal, burnable, only-XRP, and
transferable bits (`TxFlags.h:216-217`); `tfTrustLine` is
allowed only without `fixRemoveNFTokenAutoTrustLine`, and
`tfMutable` only with `featureDynamicNFT`, giving four
mask combinations (`NFTokenMint.cpp:55-81`,
`TxFlags.h:219-227`). The comment at
`NFTokenMint.cpp:58-70` records why: pre-fix, a trust-line
flag let transfers add trust lines to the issuer without
permission, inflating issuer reserve without bound.
[ANALISIS] A flag that is valid under one amendment
combination is `temINVALID_FLAG` under another, so the
same signed transaction can change validity as amendments
activate; the mask is rules-dependent, not fixed by the
transaction format.
[FAKTA] Feature declarations: `featureDynamicNFT`
supported default-yes (`features.macro:60` in
`include/xrpl/protocol/detail/`), `featureNFTokenMintOffer`
supported default-yes (`features.macro:72`),
`fixNFTokenRemint` supported default-yes
(`features.macro:88`), `fixRemoveNFTokenAutoTrustLine`
supported default-yes (`features.macro:94`), and
`featureNonFungibleTokensV1` supported obsolete
(`features.macro:141`). Those declarations alone do not
establish enablement on any live network.
[FAKTA] Field numbers: `sfTransferFee` UINT16 4,
`sfExpiration` UINT32 10, `sfNFTokenTaxon` UINT32 42,
`sfMintedNFTokens` UINT32 43, `sfFirstNFTokenSequence`
UINT32 50, `sfAmount` AMOUNT 1, `sfURI` VL 5, `sfIssuer`
ACCOUNT 4, `sfDestination` ACCOUNT 3, `sfNFTokenMinter`
ACCOUNT 9 (`include/xrpl/protocol/detail/sfields.macro:53,76,110-111,117,252,293,326-327,332`).

## A2. Token page and offer objects

[FAKTA] Tokens live in `ltNFTOKEN_PAGE` (0x0050) objects
with optional `sfPreviousPageMin`/`sfNextPageMin`, required
`sfNFTokens` array, and required previous-transaction
fields (`include/xrpl/protocol/detail/ledger_entries.macro:108-114`).
A page holds at most `dirMaxTokensPerPage` = 32 tokens
(`include/xrpl/protocol/Protocol.h:66`).
[FAKTA] Offers are `ltNFTOKEN_OFFER` (0x0037) objects with
required `sfOwner`, `sfNFTokenID`, `sfAmount`,
`sfOwnerNode`, `sfNFTokenOfferNode`, and optional
`sfDestination`/`sfExpiration`
(`ledger_entries.macro:45-55`).
[FAKTA] Bounds used below: `maxTransferFee` = 50000
(`Protocol.h:86`) and `maxTokenURILength` = 256
(`Protocol.h:223`).

## A3. Preflight: transfer fee, issuer, URI, offer fields

[FAKTA] `NFTokenMint::preflight` checks, in source order
(`NFTokenMint.cpp:83-131`): a present `sfTransferFee`
above 50000 gives `temBAD_NFTOKEN_TRANSFER_FEE`; a
positive fee without `tfTransferable` gives
`temMALFORMED` (fee 0 without the flag passes); a present
`sfIssuer` equal to `sfAccount` gives `temMALFORMED`
(the issuer field is only for minting by an authorized
minter); a present `sfURI` of length 0 or above 256 gives
`temMALFORMED`. `sfNFTokenTaxon` has no preflight bound
beyond its UINT32 field type.
[FAKTA] If any offer field is present, `sfAmount` must be
present, else `temMALFORMED`; validation then delegates to
the shared `nft::tokenOfferCreatePreflight` with the low
16 bits of the transaction flags as the token flags
(`NFTokenMint.cpp:35-39,107-128`). The shared function's
defaults make it a sell offer: owner absent and
`txFlags = lsfSellNFToken` (`NFTokenUtils.h:117-124`;
`lsfSellNFToken` = 0x1, `include/xrpl/protocol/LedgerFormats.h:180`).
[FAKTA] Shared offer preflight (`NFTokenUtils.cpp:837-894`):
a negative amount gives `temBAD_AMOUNT` only with
`fixNFTokenNegOffer`; a non-XRP amount gives
`temBAD_AMOUNT` when the token carries `flagOnlyXRP` or
the amount is zero; a zero XRP sell amount passes (the
zero check is buy-only); `sfExpiration` of 0 gives
`temBAD_EXPIRATION`; `sfDestination` equal to the minting
account gives `temMALFORMED`. The owner-field checks in
the shared function cannot fire on this path because the
owner argument is absent and the offer is a sell offer.
[ANALISIS] Ordering matters for diagnosis: an over-bound
transfer fee reports `temBAD_NFTOKEN_TRANSFER_FEE` even
when the issuer field is also self-referential, and the
mint-offer feature gate (A1) reports `temDISABLED` before
any of these field errors when offer fields are present
without `featureNFTokenMintOffer`.

## A4. Preclaim: minter authorization, expiry, offer checks

[FAKTA] When `sfIssuer` is present, preclaim requires the
issuer account to exist, else `tecNO_ISSUER`, and requires
its `sfNFTokenMinter` (absent counts as not equal) to equal
`sfAccount`, else `tecNO_PERMISSION`
(`NFTokenMint.cpp:181-196`). Without `sfIssuer` there is
no authorization check: the account mints as its own
issuer. This check runs before any offer check.
[FAKTA] With `sfAmount` present, an expired
`sfExpiration` gives `tecEXPIRED`, then the shared
`nft::tokenOfferCreatePreclaim` runs with issuer
`sfIssuer` or `sfAccount`, the low-16 token flags, and
the transfer fee or 0 (`NFTokenMint.cpp:198-218`).
[FAKTA] Shared offer preclaim (`NFTokenUtils.cpp:897-1020`):
when the token lacks `flagCreateTrustLines`, the amount
is non-native, and the transfer fee is positive, the
token issuer must exist (`tecNO_ISSUER`), must hold a
trust line for the amount issue (`tecNO_LINE`, except
that with `featureNFTokenMintOffer` an issuer identical
to the amount issuer is exempt), and that line must not
be frozen (`tecFROZEN`). A frozen amount line for the
minting account gives `tecFROZEN`. A specified
destination must exist (`tecNO_DST`) and, under
`featureDisallowIncoming`, must not disallow incoming
NFToken offers (`tecNO_PERMISSION`). Under
`fixEnforceNFTokenTrustlineV2`, a non-native amount also
passes `checkTrustlineAuthorized`, which can return
`tecNO_ISSUER`, `tecNO_LINE`, or `tecNO_AUTH`
(`NFTokenUtils.cpp:1007-1017,1096-1150`). Because this is
a sell offer, the buy-side funds check
(`tecUNFUNDED_OFFER`) does not run.
[ANALISIS] The shared preclaim also contains a
transferable/minter check returning
`tefNFTOKEN_IS_NOT_TRANSFERABLE` when the token issuer
differs from the caller, the token is not transferable,
and the caller is not the issuer's minter
(`NFTokenUtils.cpp:931-939`). On the mint path this is
redundant: a differing issuer means `sfIssuer` was
present, and A4's first check already required the caller
to be that issuer's minter. Plain mints (no `sfAmount`)
have no reserve, balance, or page-space check in
preclaim; those surface only in apply (A5).

## A5. Apply: serial, token ID, page insertion, offer, reserve

[FAKTA] `doApply` resolves the issuer as `sfIssuer` or the
account, then allocates the token serial from the issuer
account root; a missing issuer root gives `tecNO_ISSUER`
(commented as already checked in preclaim)
(`NFTokenMint.cpp:222-231,297-298`).
[FAKTA] Without `fixNFTokenRemint`, the serial is the
issuer's `sfMintedNFTokens` count (absent read as 0,
so the first serial is 0), which is then incremented;
increment overflow gives `tecMAX_SEQUENCE_REACHED`
(`NFTokenMint.cpp:233-247`). With the fix, the first mint
records `sfFirstNFTokenSequence` as the issuer's account
sequence, minus one only when the issuer mints its own
token with a sequence-consuming transaction (not a ticket
and no `sfIssuer` field, because the sequence was already
pre-incremented); the minted count increments (wrap to 0
gives `tecMAX_SEQUENCE_REACHED`), and the serial is
`sfFirstNFTokenSequence + mintedBefore`, rejected with
`tecMAX_SEQUENCE_REACHED` when it reaches or wraps past
2^32-1 (`NFTokenMint.cpp:249-295`).
[ANALISIS] The remint scheme anchors serials to the
issuer's account sequence at first mint instead of
starting at 0, so a burned token's ID cannot be recreated
by a later mint reusing a low serial; the minted count
only ever increments in both schemes. The cost is three
distinct overflow rejections instead of one.
[FAKTA] The token ID packs, big-endian, flags (2 bytes,
low 16 bits of the transaction flags), transfer fee
(2 bytes, absent read as 0), issuer AccountID (20 bytes),
ciphered taxon (4 bytes), and serial (4 bytes)
(`NFTokenMint.cpp:311-316,133-179`). The taxon is XORed
with `(384160001 * serial + 2459) mod 2^32` to spread
same-taxon tokens across pages; the cipher is reversible
by reapplying it, and changing the constants would be a
breaking change (`include/xrpl/protocol/nft.h:84-118`).
Getters read flags at offset 0, fee at 2, issuer at 4,
taxon at 24, serial at 28 (`nft.h:59-123`). The new token
object carries `sfNFTokenID` and, when present, `sfURI`;
a missing inner-object template gives `tecINTERNAL`
(`NFTokenMint.cpp:300-324`).
[FAKTA] The token is inserted into the minting account's
directory, not the issuer's, via `nft::insertToken`;
failure returns unchanged (`NFTokenMint.cpp:326-329`).
Insertion locates the candidate page, creating one when
none exists (owner count +1 via callback), reuses a page
with space (no owner-count change), or splits a full
32-token page (owner count +1), keeping equivalent
tokens (same low-96-bit page mask) together; a full page
of equivalent tokens that cannot split gives
`tecNO_SUITABLE_NFTOKEN_PAGE`, and the page array is kept
sorted by low 96 bits, then full ID
(`NFTokenUtils.cpp:65-229,231-242,279-320`).
[FAKTA] With `sfAmount`, the shared
`nft::tokenOfferCreateApply` creates the sell offer after
insertion; its failure returns unchanged
(`NFTokenMint.cpp:331-348`). It first requires the prior
balance to cover the reserve for owner count +1, else
`tecINSUFFICIENT_RESERVE`; directory insertion failures
give `tecDIR_FULL`; the offer object is flagged
`lsfSellNFToken` with owner, token ID, amount, node
indexes, and optional expiration/destination, and the
owner count increments by one
(`NFTokenUtils.cpp:1022-1094`).
[FAKTA] Final reserve rule: only when the minting
account's owner count rose during apply (new or split
page, and/or sell offer) must the prior balance cover
`accountReserve(ownerCountAfter)`, else
`tecINSUFFICIENT_RESERVE`; minting into a page with space
and no offer skips the reserve check entirely, by design
comment (`NFTokenMint.cpp:350-362`).
[ANALISIS] Reserve is page/offer-granular, not
token-granular: the first token on a new page and each
mint-with-offer can require a reserve increment, while
additional tokens into a page with space require none.
Exact reserve amounts in drops are fee-schedule state
and are not computed here. Note the offer-apply reserve
check (owner count +1 before the offer exists) and the
final check (actual owner count after) can both fire on
the same mint-with-offer.

## A6. Result codes and negative cases

[FAKTA] Malformed/gate class: `temDISABLED` (feature
gate or offer fields without `featureNFTokenMintOffer`),
`temINVALID_FLAG` (flag outside the rules-dependent
mask), `temBAD_NFTOKEN_TRANSFER_FEE` (fee above 50000),
`temMALFORMED` (positive fee non-transferable, issuer
equals account, URI length 0 or above 256, offer fields
without amount, destination equals account),
`temBAD_AMOUNT` (negative amount under
`fixNFTokenNegOffer`, IOU amount zero or on an
only-XRP token), `temBAD_EXPIRATION` (expiration 0)
(A1, A3; declarations at `include/xrpl/protocol/TER.h:87,89,91,111,114,127`).
[FAKTA] Claim/apply class: `tecNO_ISSUER` (133),
`tecNO_PERMISSION` (139, caller not the issuer's minter,
or destination disallows offers), `tecEXPIRED` (148),
`tecNO_LINE` (135), `tecFROZEN` (137), `tecNO_DST` (124),
`tecNO_AUTH` (134), `tecINSUFFICIENT_RESERVE` (141),
`tecDIR_FULL` (121), `tecINTERNAL` (144),
`tecMAX_SEQUENCE_REACHED` (154),
`tecNO_SUITABLE_NFTOKEN_PAGE` (155), and
`tefNFTOKEN_IS_NOT_TRANSFERABLE` in the shared preclaim
(A4, A5; `TER.h:186,287,290,299-305,307,310,314,320-321`).
[ANALISIS] Negative-case summary: offer fields without
the mint-offer amendment, trust-line/mutable flags under
the wrong amendment combination, fee/URI/issuer field
errors, and malformed offer amounts all fail before any
ledger state is read; unauthorized minter, expired offer,
missing/frozen trust lines, and missing or
offer-refusing destinations fail in preclaim; serial
overflow, an unsplittable full page, directory-full,
and reserve shortfalls on owner-count growth fail in
apply. A zero-XRP sell offer, fee 0 on a non-transferable
token, and minting into a page with space without
meeting a new reserve increment are the notable
passes that look like failures.

## What this does not prove

- The harness is a synthetic branch model of the cited
  lines; it does not execute postfiatd, page splitting
  internals beyond owner-count deltas, directory
  insertion, `adjustOwnerCount` reserve arithmetic in
  drops, or ledger insertion, and does not observe a
  ledger.
- Amendment enablement (`featureNonFungibleTokensV1`,
  `featureNFTokenMintOffer`, `fixRemoveNFTokenAutoTrustLine`,
  `featureDynamicNFT`, `fixNFTokenRemint`,
  `fixNFTokenNegOffer`, `fixEnforceNFTokenTrustlineV2`,
  `featureDisallowIncoming`) on any live network is not
  established; both branches of each are documented
  from source where they change behaviour.
- Delegation permission semantics for a delegatable
  NFTokenMint and the `changeNFTCounts` invariant checker
  are cited at format level only, not modelled.
- NFTokenBurn/Modify/CreateOffer/CancelOffer/AcceptOffer
  behaviour beyond the shared offer helpers, URI
  mutability after mint, and metadata behaviour are out
  of scope.
