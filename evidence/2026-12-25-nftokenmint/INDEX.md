# Claim index — NFTokenMint

Pinned postfiatd `0085a1ff885d6a446369cf73a4430f75af22be55`.
Paths: transactors `src/xrpld/app/tx/detail/`, protocol
`include/xrpl/protocol/`. NFTokenMint.cpp/.h,
NFTokenUtils.cpp/.h and Transactor.cpp/.h are
transactor-detail files unless pathed.

| Claim | Citation; harness case | Expected | Status |
|---|---|---|---|
| ttNFTOKEN_MINT=25 delegatable, taxon required, offer fields optional (A1) | transactions.macro:335-348; ledger_entries.macro:45-55,108-114; tx_format_type25_required_taxon_optional_offer_fields | format | verified |
| featureNonFungibleTokensV1 off; mint-offer off plain mint ok (A1) | Transactor.h:412-431; NFTokenMint.cpp:49-53; feature_v1_off_disabled_mint_offer_off_no_offer_ok | temDISABLED/tesSUCCESS | verified |
| Offer fields without featureNFTokenMintOffer (A1) | NFTokenMint.cpp:41-53; Transactor.h:422-424; mint_offer_off_amount_disabled_before_preflight | temDISABLED | verified |
| Mask fixRemove on, dynamic off (A1) | NFTokenMint.cpp:71-80; TxFlags.h:139-143,216-227; flags_fixremove_on_dynamic_off_trustline_mutable_rejected | temINVALID_FLAG | verified |
| Mask trustline/mutable amendment combos (A1) | NFTokenMint.cpp:71-80; TxFlags.h:219-227; flags_fixremove_off_trustline_dynamic_mutable_allowed | tesSUCCESS | verified |
| Unknown flag; universal allowed (A1) | NFTokenMint.cpp:55-81; Transactor.h:425-426; flags_unknown_rejected_universal_allowed | temINVALID_FLAG | verified |
| Default base fee signer scaling (A1) | NFTokenMint.h:30-62; Transactor.cpp:331-348; base_fee_default_signer_scaling | base+signers*base | verified |
| Transfer fee 50000 threshold (A3) | NFTokenMint.cpp:86-95; Protocol.h:86; preflight_transfer_fee_50000_transferable_ok | tesSUCCESS | verified |
| Transfer fee 50001, before issuer check (A3) | NFTokenMint.cpp:86-99; preflight_transfer_fee_50001_bad_fee_before_issuer_self | temBAD_NFTOKEN_TRANSFER_FEE | verified |
| Positive fee non-transferable; fee 0 ok (A3) | NFTokenMint.cpp:91-95; preflight_positive_fee_nontransferable_malformed | temMALFORMED | verified |
| Issuer equals account (A3) | NFTokenMint.cpp:97-99; preflight_issuer_equals_account_malformed_other_ok | temMALFORMED | verified |
| URI length bounds (A3) | NFTokenMint.cpp:101-105; Protocol.h:223; preflight_uri_empty_and_257_malformed_256_ok | temMALFORMED | verified |
| Destination/expiration without amount (A3) | NFTokenMint.cpp:107-112; preflight_destination_without_amount_malformed | temMALFORMED | verified |
| Zero XRP sell offer (A3) | NFTokenUtils.cpp:837-894; NFTokenUtils.h:117-124; preflight_sell_offer_zero_xrp_ok | tesSUCCESS | verified |
| IOU offer amount zero (A3) | NFTokenUtils.cpp:851-858; preflight_offer_iou_zero_bad_amount | temBAD_AMOUNT | verified |
| OnlyXRP token IOU offer (A3) | NFTokenUtils.cpp:851-855; nft.h:54; preflight_onlyxrp_iou_offer_bad_amount | temBAD_AMOUNT | verified |
| Negative amount fixNegOffer branches (A3) | NFTokenUtils.cpp:847-849; preflight_negative_amount_fix_on_bad_off_passes | temBAD_AMOUNT/tesSUCCESS | verified |
| Expiration 0; destination=self (A3) | NFTokenUtils.cpp:866-892; preflight_expiration_zero_bad_destination_self_malformed | temBAD_EXPIRATION/temMALFORMED | verified |
| Plain self mint preclaim (A4) | NFTokenMint.cpp:181-220; preclaim_no_issuer_no_amount_ok | tesSUCCESS | verified |
| Issuer account missing (A4) | NFTokenMint.cpp:186-191; preclaim_issuer_missing_no_issuer | tecNO_ISSUER | verified |
| Minter absent/mismatch (A4) | NFTokenMint.cpp:193-195; preclaim_minter_absent_or_mismatch_no_permission | tecNO_PERMISSION | verified |
| Authorized minter (A4) | NFTokenMint.cpp:186-196; preclaim_authorized_minter_ok | tesSUCCESS | verified |
| Expired offer, issuer check first (A4) | NFTokenMint.cpp:186-202; preclaim_expired_offer_after_issuer_check | tecEXPIRED | verified |
| IOU fee, issuer trust line missing (A4) | NFTokenUtils.cpp:909-925; preclaim_offer_iou_fee_no_line | tecNO_LINE | verified |
| Same-issuer line exemption branches (A4) | NFTokenUtils.cpp:916-925; preclaim_offer_same_issuer_line_exempt_with_mint_offer | tesSUCCESS/tecNO_LINE | verified |
| Frozen issuer/account lines (A4) | NFTokenUtils.cpp:927-928,941-942; preclaim_offer_frozen_issuer_line_and_account | tecFROZEN | verified |
| Destination missing/disallow branches (A4) | NFTokenUtils.cpp:970-985; preclaim_offer_destination_missing_and_disallow | tecNO_DST/tecNO_PERMISSION | verified |
| Trustline-authorized passthrough (A4) | NFTokenUtils.cpp:1007-1017,1096-1150; preclaim_trustline_authorized_passthrough | tecNO_AUTH | verified |
| Pre-remint serial from minted count (A5) | NFTokenMint.cpp:233-247; serial_pre_remint_first_zero_then_count | serial | verified |
| Pre-remint minted overflow (A5) | NFTokenMint.cpp:239-243; serial_pre_remint_overflow_max_sequence | tecMAX_SEQUENCE_REACHED | verified |
| Remint first self mint seq-1 (A5) | NFTokenMint.cpp:266-275; serial_remint_first_self_sequence_minus_one | serial | verified |
| Remint first ticket/minter seq (A5) | NFTokenMint.cpp:266-275; serial_remint_first_ticket_or_minter_uses_sequence | serial | verified |
| Remint offset+minted (A5) | NFTokenMint.cpp:277-294; serial_remint_subsequent_offset_plus_minted | serial | verified |
| Remint minted wrap (A5) | NFTokenMint.cpp:280-282; serial_remint_minted_wrap_max_sequence | tecMAX_SEQUENCE_REACHED | verified |
| Remint serial at 2^32-1 (A5) | NFTokenMint.cpp:286-291; serial_remint_token_seq_at_max_rejected | tecMAX_SEQUENCE_REACHED | verified |
| Remint serial wrap below offset (A5) | NFTokenMint.cpp:286-291; serial_remint_token_seq_wrap_below_offset_rejected | tecMAX_SEQUENCE_REACHED | verified |
| Token ID packing offsets (A5) | NFTokenMint.cpp:133-179; nft.h:59-123; token_id_packing_offsets_roundtrip | id | verified |
| Taxon cipher spread/reversible (A5) | nft.h:84-118; token_id_taxon_cipher_spreads_same_taxon | cipher | verified |
| Insert creates page (A5) | NFTokenUtils.cpp:65-229,279-320; insert_new_page_owner_count_plus1 | owner+1 | verified |
| Insert page with space (A5) | NFTokenUtils.cpp:65-229; insert_page_with_space_no_owner_count_change | owner+0 | verified |
| Insert full page split (A5) | NFTokenUtils.cpp:94-229; Protocol.h:66; insert_full_page_split_owner_count_plus1 | owner+1 | verified |
| Full equivalent page unsplittable (A5) | NFTokenUtils.cpp:130-180,300-301; insert_full_equivalent_page_no_suitable_page | tecNO_SUITABLE_NFTOKEN_PAGE | verified |
| Template missing; insert failure passthrough (A5) | NFTokenMint.cpp:304-329; apply_template_missing_internal_insert_failure_passthrough | tecINTERNAL/passthrough | verified |
| Sell offer fields owner+1 (A5) | NFTokenUtils.cpp:1022-1094; apply_offer_fields_owner_count_plus1 | offer | verified |
| Offer reserve/dir-full (A5) | NFTokenUtils.cpp:1034-1057; apply_offer_reserve_and_dir_full | tecINSUFFICIENT_RESERVE/tecDIR_FULL | verified |
| Final reserve skipped owner unchanged (A5) | NFTokenMint.cpp:350-362; apply_final_reserve_skipped_when_owner_count_unchanged | tesSUCCESS | verified |
| Final reserve owner rises (A5) | NFTokenMint.cpp:354-361; apply_final_reserve_checked_when_owner_count_rises | tecINSUFFICIENT_RESERVE | verified |
| Offer owner rise final reserve (A5) | NFTokenMint.cpp:331-362; apply_offer_owner_count_rise_triggers_final_reserve | tecINSUFFICIENT_RESERVE | verified |
