# Locators and digests

Three addresses, each a 301 straight to the page below it — no interstitial, no "click to continue" page between a reader and the artefact:

| what | address | lands on |
|---|---|---|
| the repository | https://tinyurl.com/26pu82os | https://github.com/stevenzhao07/verdict-gates |
| the probe of a published corpus | https://tinyurl.com/23g7wdlv | https://github.com/stevenzhao07/verdict-gates/tree/main/review/kai-policy-change |
| the SCC slice | https://tinyurl.com/2ax7n2e3 | https://github.com/stevenzhao07/verdict-gates/tree/main/review/uibc-core-scc |

Long addresses are the canonical ones; the short addresses exist because a mail client breaks a 78-character path.

## Probe of a published corpus

`https://github.com/stevenzhao07/verdict-gates/tree/main/review/kai-policy-change`

| file | bytes | sha256 |
|---|---|---|
| `PROBE-OUTPUT.txt` | 1432 | `9A370A172057D8F78FAF92FEADA708BA1FBD5EA7C222525A3E1A7DD15CB9C0EC` |
| `README.md` | 4793 | `E67FCE9EAF096BB9DBFEF037A547D57221CD50E11D520DE3B64080262B92A19B` |
| `probe_kai_policy_change.py` | 4955 | `8930C8455553CC89A95B8A0CCA5024E1B6F74E8CA9805EE5C089CE91F190466B` |

## SCC-01..15 slice

`https://github.com/stevenzhao07/verdict-gates/tree/main/review/uibc-core-scc`

| file | bytes | sha256 |
|---|---|---|
| `KNOWN-GAPS.md` | 1113 | `56DB95259EBC5EF27631AE6C44EF4E79AED6C2FEFA8064BDE05ED8BA36E80060` |
| `MANIFEST.sha256` | 751 | `DC909E54E37E0CEDCCCA1C930D447E6A6E459545FB7E853A184B9080DC35C42D` |
| `README.md` | 3455 | `BA636674735223BFFD878BA05024C2B1E73647D740FC95E114AFFF6BEB43CC53` |
| `SCC-MAP.md` | 5808 | `DB09CC3FDEFF034E4EB48166A27DFD6C80FFADC85DF01E7F29D60AC08F4D7589` |
| `SCC-ROWS.csv` | 3766 | `9EF9A23881337F81BB18DC7CC749D3334644D5663A3306DF9E6E5AD72C0D1F69` |
| `SOURCE-REVISION.txt` | 910 | `B6135A4776E43EA75627D5C7E7507F74C7A0EE1539E09B55981FB3B3B0B648E7` |
| `conformance-README.md` | 10328 | `11F07F62ED2AECA00DAE60E0D4DCC95480BEBEB4DA1CE9BA6FCB22CAA6A3F316` |
| `conformance-coverage.json` | 3219 | `BB6570730B3EAEAD2CB6978AE8B6A10D35AAF37A338ECFE9170A553CC3DBB297` |
| `conformance-manifest.json` | 26454 | `FC2B578242F6EC064DB8DE687D5B380C4A41D4BEA7C7013091C5CD094E070AF7` |
| `run_output.txt` | 2631 | `F116793CD2840F63D58CFFD2512C70A4A36CB5B33F803BF14E2EFFD4AB665B7B` |

## How a digest here can be checked without trusting this file

1. Recompute it from the file you downloaded: `python -c "import hashlib,sys;print(hashlib.sha256(open(sys.argv[1],'rb').read()).hexdigest().upper())" FILE`.
2. Compare with the digest quoted in the letter that sent you here, which travelled by mail, not through this repository.
3. Compare with the commit that introduced this file; the bytes and the commit are two identities for the same thing, and they were produced at different times by different mechanisms.

Agreement across those three is what makes the locator usable. A digest that only exists next to its own file is a label, not a check.

