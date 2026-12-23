import io
import re
import os

import pandas as pd
from flask import Flask, request, send_file, render_template, jsonify

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024  # 16 MB max upload

def _norm(s: str) -> str:
    """Lower-case, strip spaces / dots / underscores / hyphens."""
    return re.sub(r"[\s._\-]+", "", str(s)).lower()

_REQUIRED = {
    "firstname": "First Name",
    "duepaymentdate": "Due Payment Date",
    "minimumpaymentdue": "Minimum Payment Due",
    "mobilenumber": "Mobile Number",
}

_MOBILE_ALIASES = {"mobileno", "mobilenumber", "mobilenumber.", "mobileno."}


def find_columns(df: pd.DataFrame) -> dict:
    """
    Return a mapping of canonical key -> actual DataFrame column name.
    Raises ValueError listing any columns that could not be matched.
    """
    mapping = {}
    duplicate_keys = set()
    for col in df.columns:
        n = _norm(col)

        if n in _REQUIRED:
            if n in mapping:
                duplicate_keys.add(n)
            else:
                mapping[n] = col

        if n in _MOBILE_ALIASES:
            if "mobilenumber" in mapping and mapping["mobilenumber"] != col:
                duplicate_keys.add("mobilenumber")
            else:
                mapping["mobilenumber"] = col

    if duplicate_keys:
        duplicates = sorted({_REQUIRED[key] for key in duplicate_keys if key in _REQUIRED})
        if duplicates:
            raise ValueError(
                f"Multiple matching columns found for: {', '.join(duplicates)}"
            )

    missing = [_REQUIRED[k] for k in _REQUIRED if k not in mapping]
    if missing:
        raise ValueError(f"Missing column(s): {', '.join(missing)}")
    return mapping

def normalise_phone(raw) -> str:
    """
    Ensure the number starts with a single leading zero.
    Strips whitespace, dashes, spaces.  Handles numbers that arrive as
    integers (e.g. 712345678) or strings with country-code prefix (+254…, 254…).
    """
    if raw is None:
        return ""

    text = str(raw).strip()
    if not text or text.lower() in {"nan", "nat", "none", "null"}:
        return ""

    text = text.replace(",", "")
    if re.fullmatch(r"\d+\.0+", text):
        text = text.split(".", 1)[0]

    s = re.sub(r"[\s\-\(\)]", "", text)
    s = re.sub(r"^\+", "", s)

    if s.startswith("254") and len(s) > 9:
        s = "0" + s[3:]

    if not s.startswith("0"):
        s = "0" + s

    s = re.sub(r"\D", "", s)
    return s


def _display_value(raw) -> str:
    if raw is None:
        return ""
    text = str(raw).strip()
    if text.lower() in {"", "nan", "nat", "none", "null"}:
        return ""
    if re.fullmatch(r"\d+\.0+", text):
        return text.split(".", 1)[0]
    return text

def build_sms_df(df: pd.DataFrame) -> pd.DataFrame:
    mapping = find_columns(df)

    rows = []
    for _, r in df.iterrows():
        name = _display_value(r[mapping["firstname"]])
        date = _display_value(r[mapping["duepaymentdate"]])
        amount = _display_value(r[mapping["minimumpaymentdue"]])
        mobile = normalise_phone(r[mapping["mobilenumber"]])

        if not mobile:
            continue

        message = (
            f"Dear {name}, your minimum payment of Kes. {amount} "
            f"is due on {date}. "
            "Pay via Paybill 200999; account number is your full card number. "
            "If you have already paid, please ignore this message."
        )
        rows.append({"Mobile Number": mobile, "Message": message})

    return pd.DataFrame(rows, columns=["Mobile Number", "Message"])

@app.route("/")
def index():
    return render_template("index.html")


def _read_upload(f):
    """Read the uploaded file into a DataFrame."""
    ext = os.path.splitext(f.filename)[1].lower()
    if ext in (".xlsx", ".xls"):
        return pd.read_excel(f, dtype=str)
    elif ext == ".csv":
        return pd.read_csv(f, dtype=str)
    else:
        raise ValueError("Unsupported file type. Use .xlsx, .xls or .csv.")


@app.route("/preview", methods=["POST"])
def preview():
    """Return the first 5 converted rows as JSON for the front-end preview."""
    if "file" not in request.files:
        return jsonify(error="No file uploaded."), 400
    f = request.files["file"]
    if not f.filename:
        return jsonify(error="Empty filename."), 400
    try:
        df = _read_upload(f)
        df.columns = [str(c).strip() for c in df.columns]
        out_df = build_sms_df(df)
    except ValueError as exc:
        return jsonify(error=str(exc)), 422
    except Exception as exc:
        return jsonify(error=f"Could not read file: {exc}"), 500

    rows = out_df[["Mobile Number", "Message"]].head(5).values.tolist()
    return jsonify(total=len(out_df), rows=rows)


@app.route("/convert", methods=["POST"])
def convert():
    if "file" not in request.files:
        return jsonify(error="No file uploaded."), 400

    f = request.files["file"]
    if not f.filename:
        return jsonify(error="Empty filename."), 400

    try:
        df = _read_upload(f)
        df.columns = [str(c).strip() for c in df.columns]
        out_df = build_sms_df(df)
    except ValueError as exc:
        return jsonify(error=str(exc)), 422
    except Exception as exc:
        return jsonify(error=f"Could not read file: {exc}"), 500

    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        out_df.to_excel(writer, index=False, sheet_name="SMS Output")
    buf.seek(0)

    return send_file(
        buf,
        as_attachment=True,
        download_name="sms_output.xlsx",
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


if __name__ == "__main__":
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1", port=5000)
