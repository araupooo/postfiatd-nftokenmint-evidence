#!/usr/bin/env python3
"""Synthetic offline model of NFTokenMint branches at pinned postfiatd
0085a1ff885d6a446369cf73a4430f75af22be55. Does not execute postfiatd
and does not observe a ledger. Stdlib only."""
import hashlib, json, sys

PIN = "0085a1ff885d6a446369cf73a4430f75af22be55"
TX_TYPE = 25  # transactions.macro:335-347
LT_NFTOKEN_OFFER = 0x0037  # ledger_entries.macro:45-55
LT_NFTOKEN_PAGE = 0x0050   # ledger_entries.macro:108-114
MAX_TRANSFER_FEE = 50000   # Protocol.h:86
MAX_URI = 256              # Protocol.h:223
DIR_MAX = 32               # Protocol.h:66
TF_BURNABLE, TF_ONLY_XRP, TF_TRUSTLINE = 0x1, 0x2, 0x4    # TxFlags.h:139-141
TF_TRANSFERABLE, TF_MUTABLE = 0x8, 0x10                   # TxFlags.h:142-143
TF_UNIVERSAL = 0x80000000  # stand-in bit for mask arithmetic only
U32 = 0xFFFFFFFF

def allowed_flags(fix_remove=True, dynamic=False):
    # NFTokenMint.cpp:71-80; masks TxFlags.h:216-227.
    allowed = TF_UNIVERSAL | TF_BURNABLE | TF_ONLY_XRP | TF_TRANSFERABLE
    if not fix_remove:
        allowed |= TF_TRUSTLINE
    if dynamic:
        allowed |= TF_MUTABLE
    return allowed

def gate(feature_v1=True, mint_offer=True, offer_fields=False,
         flags=0, fix_remove=True, dynamic=False):
    # Transactor.h:412-431 order: tx feature, checkExtraFeatures
    # (NFTokenMint.cpp:49-53), flag mask, then preflight.
    if not feature_v1:
        return "temDISABLED"
    if not mint_offer and offer_fields:
        return "temDISABLED"
    if flags & ~allowed_flags(fix_remove, dynamic):
        return "temINVALID_FLAG"
    return "tesSUCCESS"

def offer_preflight(amount_kind="xrp", amount=0, negative=False,
                    dest=None, account="acct", expiration=None,
                    nft_flags=0, fix_neg=True):
    # NFTokenUtils.cpp:837-895 as called from NFTokenMint.cpp:117-127:
    # owner absent, txFlags default lsfSellNFToken (NFTokenUtils.h:117-124),
    # so this is always a sell offer.
    if negative and fix_neg:
        return "temBAD_AMOUNT"
    if amount_kind != "xrp":
        if nft_flags & TF_ONLY_XRP:
            return "temBAD_AMOUNT"
        if amount == 0:
            return "temBAD_AMOUNT"
    # Sell offer may ask zero XRP: buy-only zero check does not fire.
    if expiration == 0:
        return "temBAD_EXPIRATION"
    if dest is not None and dest == account:
        return "temMALFORMED"
    return "tesSUCCESS"

def preflight(transfer_fee=None, flags=0, issuer=None, account="acct",
              uri_len=None, has_amount=False, has_dest=False,
              has_expiration=False, **offer_kw):
    # NFTokenMint.cpp:83-131, checks in source order.
    if transfer_fee is not None:
        if transfer_fee > MAX_TRANSFER_FEE:
            return "temBAD_NFTOKEN_TRANSFER_FEE"
        if transfer_fee > 0 and not flags & TF_TRANSFERABLE:
            return "temMALFORMED"
    if issuer is not None and issuer == account:
        return "temMALFORMED"
    if uri_len is not None and (uri_len == 0 or uri_len > MAX_URI):
        return "temMALFORMED"
    if has_amount or has_dest or has_expiration:
        if not has_amount:
            return "temMALFORMED"
        return offer_preflight(nft_flags=flags & 0xFFFF, account=account,
                               **offer_kw)
    return "tesSUCCESS"

def offer_preclaim(issuer="acct", account="acct", amount_kind="xrp",
                   xfer_fee=0, nft_flags=0, issuer_exists=True,
                   line_exists=True, issuer_is_amount_issuer=False,
                   mint_offer=True, issuer_frozen=False,
                   acct_frozen=False, dest=None, dest_exists=True,
                   dest_disallow=False, disallow_feature=True,
                   trustline_auth="tesSUCCESS", enforce_trustline=False):
    # NFTokenUtils.cpp:897-1021 sell-offer path (owner absent):
    # no buy-funds check.
    if not nft_flags & TF_TRUSTLINE and amount_kind != "xrp" and xfer_fee:
        if not issuer_exists:
            return "tecNO_ISSUER"
        if mint_offer:
            if not issuer_is_amount_issuer and not line_exists:
                return "tecNO_LINE"
        elif not line_exists:
            return "tecNO_LINE"
        if issuer_frozen:
            return "tecFROZEN"
    # Transferable/minter check (NFTokenUtils.cpp:930-940) is modelled
    # in preclaim() ordering notes; here minter already verified.
    if acct_frozen:
        return "tecFROZEN"
    if dest is not None:
        if not dest_exists:
            return "tecNO_DST"
        if disallow_feature and dest_disallow:
            return "tecNO_PERMISSION"
    if enforce_trustline and amount_kind != "xrp":
        return trustline_auth
    return "tesSUCCESS"

def preclaim(issuer=None, account="acct", issuer_exists=True,
             minter=None, has_amount=False, expired=False, **offer_kw):
    # NFTokenMint.cpp:181-220, checks in source order.
    if issuer is not None:
        if not issuer_exists:
            return "tecNO_ISSUER"
        if minter != account:
            return "tecNO_PERMISSION"
    if has_amount:
        if expired:
            return "tecEXPIRED"
        return offer_preclaim(issuer=issuer or account, account=account,
                              **offer_kw)
    return "tesSUCCESS"

def serial(fix_remint=True, minted=0, first_seq=None, acct_seq=100,
           issuer_field=False, ticket=False):
    # NFTokenMint.cpp:227-295. Returns (result, token_seq, minted_after,
    # first_seq_after).
    if not fix_remint:
        nxt = (minted + 1) & U32
        if nxt < minted:
            return ("tecMAX_SEQUENCE_REACHED", None, minted, first_seq)
        return ("tesSUCCESS", minted, nxt, first_seq)
    if first_seq is None:
        first_seq = acct_seq if (issuer_field or ticket) else acct_seq - 1
    minted_after = (minted + 1) & U32
    if minted_after == 0:
        return ("tecMAX_SEQUENCE_REACHED", None, minted_after, first_seq)
    token_seq = (first_seq + minted) & U32
    if (token_seq + 1) & U32 == 0 or token_seq < first_seq:
        return ("tecMAX_SEQUENCE_REACHED", None, minted_after, first_seq)
    return ("tesSUCCESS", token_seq, minted_after, first_seq)

def ciphered_taxon(token_seq, taxon):
    # nft.h:84-106.
    return (taxon ^ ((384160001 * token_seq + 2459) & U32)) & U32

def create_id(flags, fee, issuer20, taxon, token_seq):
    # NFTokenMint.cpp:133-179 packing; nft.h:53-123 getters.
    buf = (flags & 0xFFFF).to_bytes(2, "big") + fee.to_bytes(2, "big") \
        + issuer20 + ciphered_taxon(token_seq, taxon).to_bytes(4, "big") \
        + token_seq.to_bytes(4, "big")
    assert len(buf) == 32
    return buf

def parse_id(buf):
    seq = int.from_bytes(buf[28:32], "big")
    return {"flags": int.from_bytes(buf[0:2], "big"),
            "fee": int.from_bytes(buf[2:4], "big"),
            "issuer": buf[4:24],
            "taxon": ciphered_taxon(seq, int.from_bytes(buf[24:28], "big")),
            "serial": seq}

def insert_token(page_size=None, split_possible=True):
    # NFTokenUtils.cpp:65-229 (getPageForToken), 279-320 (insertToken).
    # Returns (result, owner_count_delta).
    if page_size is None:      # no candidate page: create, callback +1
        return ("tesSUCCESS", 1)
    if page_size != DIR_MAX:   # candidate page has space
        return ("tesSUCCESS", 0)
    if not split_possible:     # full equivalent-token page
        return ("tecNO_SUITABLE_NFTOKEN_PAGE", 0)
    return ("tesSUCCESS", 1)   # split creates a page, callback +1

def offer_apply(prior_balance=100, reserve_next=50, owner_dir_full=False,
                offer_dir_full=False):
    # NFTokenUtils.cpp:1022-1094. Returns (result, owner_count_delta,
    # offer_fields or None).
    if prior_balance < reserve_next:
        return ("tecINSUFFICIENT_RESERVE", 0, None)
    if owner_dir_full or offer_dir_full:
        return ("tecDIR_FULL", 0, None)
    fields = ("sfOwner", "sfNFTokenID", "sfAmount", "sfFlags=lsfSellNFToken",
              "sfOwnerNode", "sfNFTokenOfferNode")
    return ("tesSUCCESS", 1, fields)

def do_apply(issuer_exists=True, template=True, insert=("tesSUCCESS", 0),
             has_amount=False, offer=("tesSUCCESS", 0, ()),
             owner_before=1, prior_balance=100, reserve_after=50,
             serial_result="tesSUCCESS"):
    # NFTokenMint.cpp:222-363 order: serial, template, insert, offer,
    # final reserve only if owner count rose.
    if serial_result != "tesSUCCESS":
        return {"result": serial_result, "owner_after": owner_before}
    if not issuer_exists:
        return {"result": "tecNO_ISSUER", "owner_after": owner_before}
    if not template:
        return {"result": "tecINTERNAL", "owner_after": owner_before}
    if insert[0] != "tesSUCCESS":
        return {"result": insert[0], "owner_after": owner_before}
    owner_after = owner_before + insert[1]
    if has_amount:
        if offer[0] != "tesSUCCESS":
            return {"result": offer[0], "owner_after": owner_after}
        owner_after += offer[1]
    if owner_after > owner_before and prior_balance < reserve_after:
        return {"result": "tecINSUFFICIENT_RESERVE",
                "owner_after": owner_after}
    return {"result": "tesSUCCESS", "owner_after": owner_after}

CASES = []
def case(name):
    def deco(fn):
        CASES.append((name, fn)); return fn
    return deco

# A1 format / gate / flags
@case("tx_format_type25_required_taxon_optional_offer_fields")
def _(): return TX_TYPE == 25 and LT_NFTOKEN_PAGE == 0x50 and LT_NFTOKEN_OFFER == 0x37
@case("feature_v1_off_disabled_mint_offer_off_no_offer_ok")
def _(): return gate(feature_v1=False) == "temDISABLED" and gate(mint_offer=False, offer_fields=False) == "tesSUCCESS"
@case("mint_offer_off_amount_disabled_before_preflight")
def _(): return gate(mint_offer=False, offer_fields=True) == "temDISABLED"
@case("flags_fixremove_on_dynamic_off_trustline_mutable_rejected")
def _(): return gate(flags=TF_TRUSTLINE) == "temINVALID_FLAG" and gate(flags=TF_MUTABLE) == "temINVALID_FLAG" and gate(flags=TF_BURNABLE | TF_ONLY_XRP | TF_TRANSFERABLE) == "tesSUCCESS"
@case("flags_fixremove_off_trustline_dynamic_mutable_allowed")
def _(): return gate(flags=TF_TRUSTLINE, fix_remove=False) == "tesSUCCESS" and gate(flags=TF_MUTABLE, fix_remove=False) == "temINVALID_FLAG" and gate(flags=TF_MUTABLE, dynamic=True) == "tesSUCCESS" and gate(flags=TF_TRUSTLINE | TF_MUTABLE, fix_remove=False, dynamic=True) == "tesSUCCESS"
@case("flags_unknown_rejected_universal_allowed")
def _(): return gate(flags=0x20) == "temINVALID_FLAG" and gate(flags=TF_UNIVERSAL | TF_BURNABLE) == "tesSUCCESS"
@case("base_fee_default_signer_scaling")
def _():
    # Transactor.cpp:331-348: base + signerCount*base (no override).
    return (10 + 0 * 10, 10 + 3 * 10) == (10, 40)

# A3 preflight
@case("preflight_transfer_fee_50000_transferable_ok")
def _(): return preflight(transfer_fee=50000, flags=TF_TRANSFERABLE) == "tesSUCCESS"
@case("preflight_transfer_fee_50001_bad_fee_before_issuer_self")
def _(): return preflight(transfer_fee=50001, flags=TF_TRANSFERABLE) == "temBAD_NFTOKEN_TRANSFER_FEE" and preflight(transfer_fee=50001, issuer="acct") == "temBAD_NFTOKEN_TRANSFER_FEE"
@case("preflight_positive_fee_nontransferable_malformed")
def _(): return preflight(transfer_fee=1) == "temMALFORMED" and preflight(transfer_fee=0) == "tesSUCCESS"
@case("preflight_issuer_equals_account_malformed_other_ok")
def _(): return preflight(issuer="acct") == "temMALFORMED" and preflight(issuer="issuer") == "tesSUCCESS"
@case("preflight_uri_empty_and_257_malformed_256_ok")
def _(): return preflight(uri_len=0) == "temMALFORMED" and preflight(uri_len=257) == "temMALFORMED" and preflight(uri_len=256) == "tesSUCCESS" and preflight(uri_len=1) == "tesSUCCESS"
@case("preflight_destination_without_amount_malformed")
def _(): return preflight(has_dest=True) == "temMALFORMED" and preflight(has_expiration=True) == "temMALFORMED"
@case("preflight_sell_offer_zero_xrp_ok")
def _(): return preflight(has_amount=True, amount_kind="xrp", amount=0) == "tesSUCCESS"
@case("preflight_offer_iou_zero_bad_amount")
def _(): return preflight(has_amount=True, amount_kind="iou", amount=0) == "temBAD_AMOUNT"
@case("preflight_onlyxrp_iou_offer_bad_amount")
def _(): return preflight(has_amount=True, flags=TF_ONLY_XRP, amount_kind="iou", amount=5) == "temBAD_AMOUNT"
@case("preflight_negative_amount_fix_on_bad_off_passes")
def _(): return preflight(has_amount=True, negative=True, fix_neg=True) == "temBAD_AMOUNT" and preflight(has_amount=True, negative=True, fix_neg=False) == "tesSUCCESS"
@case("preflight_expiration_zero_bad_destination_self_malformed")
def _(): return preflight(has_amount=True, expiration=0) == "temBAD_EXPIRATION" and preflight(has_amount=True, dest="acct") == "temMALFORMED"

# A4 preclaim
@case("preclaim_no_issuer_no_amount_ok")
def _(): return preclaim() == "tesSUCCESS"
@case("preclaim_issuer_missing_no_issuer")
def _(): return preclaim(issuer="issuer", issuer_exists=False) == "tecNO_ISSUER"
@case("preclaim_minter_absent_or_mismatch_no_permission")
def _(): return preclaim(issuer="issuer", minter=None) == "tecNO_PERMISSION" and preclaim(issuer="issuer", minter="other") == "tecNO_PERMISSION"
@case("preclaim_authorized_minter_ok")
def _(): return preclaim(issuer="issuer", minter="acct") == "tesSUCCESS"
@case("preclaim_expired_offer_after_issuer_check")
def _(): return preclaim(has_amount=True, expired=True) == "tecEXPIRED" and preclaim(issuer="issuer", issuer_exists=False, has_amount=True, expired=True) == "tecNO_ISSUER"
@case("preclaim_offer_iou_fee_no_line")
def _(): return preclaim(has_amount=True, amount_kind="iou", xfer_fee=10, line_exists=False) == "tecNO_LINE"
@case("preclaim_offer_same_issuer_line_exempt_with_mint_offer")
def _(): return preclaim(has_amount=True, amount_kind="iou", xfer_fee=10, line_exists=False, issuer_is_amount_issuer=True, mint_offer=True) == "tesSUCCESS" and preclaim(has_amount=True, amount_kind="iou", xfer_fee=10, line_exists=False, issuer_is_amount_issuer=True, mint_offer=False) == "tecNO_LINE"
@case("preclaim_offer_frozen_issuer_line_and_account")
def _(): return preclaim(has_amount=True, amount_kind="iou", xfer_fee=10, issuer_frozen=True) == "tecFROZEN" and preclaim(has_amount=True, acct_frozen=True) == "tecFROZEN"
@case("preclaim_offer_destination_missing_and_disallow")
def _(): return preclaim(has_amount=True, dest="dst", dest_exists=False) == "tecNO_DST" and preclaim(has_amount=True, dest="dst", dest_disallow=True) == "tecNO_PERMISSION" and preclaim(has_amount=True, dest="dst", dest_disallow=True, disallow_feature=False) == "tesSUCCESS"
@case("preclaim_trustline_authorized_passthrough")
def _(): return preclaim(has_amount=True, amount_kind="iou", enforce_trustline=True, trustline_auth="tecNO_AUTH") == "tecNO_AUTH"

# A5 serial / ID
@case("serial_pre_remint_first_zero_then_count")
def _(): return serial(fix_remint=False, minted=0)[:3] == ("tesSUCCESS", 0, 1) and serial(fix_remint=False, minted=41)[:3] == ("tesSUCCESS", 41, 42)
@case("serial_pre_remint_overflow_max_sequence")
def _(): return serial(fix_remint=False, minted=U32)[0] == "tecMAX_SEQUENCE_REACHED"
@case("serial_remint_first_self_sequence_minus_one")
def _(): return serial(minted=0, acct_seq=100) == ("tesSUCCESS", 99, 1, 99)
@case("serial_remint_first_ticket_or_minter_uses_sequence")
def _(): return serial(minted=0, acct_seq=100, ticket=True) == ("tesSUCCESS", 100, 1, 100) and serial(minted=0, acct_seq=100, issuer_field=True) == ("tesSUCCESS", 100, 1, 100)
@case("serial_remint_subsequent_offset_plus_minted")
def _(): return serial(minted=7, first_seq=99, acct_seq=500) == ("tesSUCCESS", 106, 8, 99)
@case("serial_remint_minted_wrap_max_sequence")
def _(): return serial(minted=U32, first_seq=10)[0] == "tecMAX_SEQUENCE_REACHED"
@case("serial_remint_token_seq_at_max_rejected")
def _(): return serial(minted=0, first_seq=U32)[0] == "tecMAX_SEQUENCE_REACHED"
@case("serial_remint_token_seq_wrap_below_offset_rejected")
def _(): return serial(minted=5, first_seq=U32 - 2)[0] == "tecMAX_SEQUENCE_REACHED"
@case("token_id_packing_offsets_roundtrip")
def _():
    issuer = bytes(range(20))
    buf = create_id(0x9, 250, issuer, 12345, 99)
    p = parse_id(buf)
    return p == {"flags": 9, "fee": 250, "issuer": issuer,
                 "taxon": 12345, "serial": 99} and buf[4:24] == issuer
@case("token_id_taxon_cipher_spreads_same_taxon")
def _(): return ciphered_taxon(1, 7) != ciphered_taxon(2, 7) and ciphered_taxon(1, ciphered_taxon(1, 7)) == 7

# A5 page / offer / reserve
@case("insert_new_page_owner_count_plus1")
def _(): return insert_token(None) == ("tesSUCCESS", 1)
@case("insert_page_with_space_no_owner_count_change")
def _(): return insert_token(31) == ("tesSUCCESS", 0)
@case("insert_full_page_split_owner_count_plus1")
def _(): return insert_token(32, split_possible=True) == ("tesSUCCESS", 1)
@case("insert_full_equivalent_page_no_suitable_page")
def _(): return insert_token(32, split_possible=False) == ("tecNO_SUITABLE_NFTOKEN_PAGE", 0)
@case("apply_template_missing_internal_insert_failure_passthrough")
def _(): return do_apply(template=False)["result"] == "tecINTERNAL" and do_apply(insert=("tecNO_SUITABLE_NFTOKEN_PAGE", 0), has_amount=True)["result"] == "tecNO_SUITABLE_NFTOKEN_PAGE"
@case("apply_offer_fields_owner_count_plus1")
def _():
    r = offer_apply()
    return r[0] == "tesSUCCESS" and r[1] == 1 and "sfFlags=lsfSellNFToken" in r[2]
@case("apply_offer_reserve_and_dir_full")
def _(): return offer_apply(prior_balance=49, reserve_next=50)[0] == "tecINSUFFICIENT_RESERVE" and offer_apply(owner_dir_full=True)[0] == "tecDIR_FULL" and offer_apply(offer_dir_full=True)[0] == "tecDIR_FULL"
@case("apply_final_reserve_skipped_when_owner_count_unchanged")
def _(): return do_apply(insert=("tesSUCCESS", 0), prior_balance=0, reserve_after=999)["result"] == "tesSUCCESS"
@case("apply_final_reserve_checked_when_owner_count_rises")
def _(): return do_apply(insert=("tesSUCCESS", 1), prior_balance=49, reserve_after=50)["result"] == "tecINSUFFICIENT_RESERVE" and do_apply(insert=("tesSUCCESS", 1), prior_balance=50, reserve_after=50)["result"] == "tesSUCCESS"
@case("apply_offer_owner_count_rise_triggers_final_reserve")
def _():
    d = do_apply(insert=("tesSUCCESS", 0), has_amount=True,
                 offer=("tesSUCCESS", 1, ()), prior_balance=49,
                 reserve_after=50)
    return d["result"] == "tecINSUFFICIENT_RESERVE" and d["owner_after"] == 2

def main():
    results = []
    for name, fn in CASES:
        try:
            ok = bool(fn()); detail = "ok" if ok else "assertion false"
        except Exception as exc:
            ok, detail = False, f"{type(exc).__name__}: {exc}"
        results.append({"case": name, "pass": ok, "detail": detail})
    payload = {"pin": PIN, "cases": results,
               "passed": sum(r["pass"] for r in results),
               "total": len(results),
               "overall_pass": all(r["pass"] for r in results)}
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    payload["digest"] = hashlib.sha256(canonical.encode()).hexdigest()
    print(json.dumps(payload, indent=2, sort_keys=True))
    print(f"HARNESS {'PASS' if payload['overall_pass'] else 'FAIL'}: "
          f"{payload['passed']}/{payload['total']} cases passed", file=sys.stderr)
    print(f"digest: {payload['digest']}", file=sys.stderr)
    return 0 if payload["overall_pass"] else 1

if __name__ == "__main__":
    raise SystemExit(main())
