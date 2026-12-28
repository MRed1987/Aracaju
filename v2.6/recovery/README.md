# Exact archive reconstruction — v2.6.0

This is a lossless, SHA-256-verified copy recipe for the standalone 1.57 GB v2.6 archive. It exists as a fallback because direct release-asset uploads failed. All 61 binary chunks total just 7.9 MB. The complete reconstructed file is byte-identical to the originally tested v2.6 ZIP.

Download or clone this repository, then from its root run (Python 3.11+):

```sh
python v2.6/recovery/reconstruct.py --download-base --extract-previews
```

If you already downloaded the exact v2.5 release ZIP, pass its path using `--base PATH` instead. Keep the 61 binary files and manifest beside the script. It checks every input SHA-256, reconstructs the new archive, checks the complete ZIP integrity and verifies the output SHA-256. It does not modify the earlier save. Once produced, the standalone ZIP needs no previous release, scripts, Python or mods to play.

Output SHA-256: `154039ce7e20d531ae06aaa553dbcc0a80e6d84eb88fc39931911d7fb70fd7e0`.
