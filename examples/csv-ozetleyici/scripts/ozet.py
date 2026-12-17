#!/usr/bin/env python3
"""CSV dosyasını sütun sütun özetleyip JSON olarak yazdırır."""

import argparse
import csv
import json
import sys

NUMERIC_RATIO = 0.9


def to_number(text):
    text = text.strip().replace(" ", "")
    if not text:
        return None
    if "," in text and "." in text:
        # 1.234,56 (Türkçe) ya da 1,234.56 (İngilizce)
        if text.rfind(",") > text.rfind("."):
            text = text.replace(".", "").replace(",", ".")
        else:
            text = text.replace(",", "")
    elif "," in text:
        text = text.replace(",", ".")
    try:
        return float(text)
    except ValueError:
        return None


def summarize(rows, header):
    columns = []
    for index, name in enumerate(header):
        values = [row[index] if index < len(row) else "" for row in rows]
        filled = [v for v in values if v.strip()]
        numbers = [n for n in (to_number(v) for v in filled) if n is not None]
        column = {"ad": name, "bos": len(values) - len(filled)}
        if filled and len(numbers) / len(filled) >= NUMERIC_RATIO:
            column.update(
                tur="sayi",
                toplam=round(sum(numbers), 4),
                ortalama=round(sum(numbers) / len(numbers), 4),
                en_kucuk=min(numbers),
                en_buyuk=max(numbers),
                sayi_olmayan=len(filled) - len(numbers),
            )
        else:
            column.update(tur="metin", farkli_deger=len(set(filled)))
        columns.append(column)
    return {"satir": len(rows), "sutun": len(header), "sutunlar": columns}


def main():
    parser = argparse.ArgumentParser(description="CSV dosyasını özetler")
    parser.add_argument("dosya", help="CSV dosyası")
    parser.add_argument("--ayrac", default=",", help="sütun ayracı (varsayılan virgül)")
    args = parser.parse_args()
    with open(args.dosya, encoding="utf-8-sig", newline="") as handle:
        reader = csv.reader(handle, delimiter=args.ayrac)
        try:
            header = next(reader)
        except StopIteration:
            print("hata: dosya boş", file=sys.stderr)
            return 1
        rows = [row for row in reader if any(cell.strip() for cell in row)]
    json.dump(summarize(rows, header), sys.stdout, ensure_ascii=False, indent=2)
    print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
