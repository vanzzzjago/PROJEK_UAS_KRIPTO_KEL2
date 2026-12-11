import gradio as gr
import hashlib, json
import qrcode


def extended_gcd(a, b):
    if a == 0:
        return b, 0, 1
    gcd, x1, y1 = extended_gcd(b % a, a)
    return gcd, y1 - (b // a) * x1, x1


def mod_inverse(e, phi):
    gcd, x, _ = extended_gcd(e, phi)
    if gcd != 1:
        raise ValueError("e dan phi(n) harus relatif prima (gcd = 1)")
    return x % phi


def compute_digest(data_dict, n):
    canonical_str = json.dumps(data_dict, sort_keys=True)
    sha256_hex = hashlib.sha256(
        canonical_str.encode('utf-8')
    ).hexdigest()
    return sha256_hex, int(sha256_hex, 16) % n


# Fungsi Tab 1: Pembangkitan Kunci
def gen_keys(p, q, e):
    try:
        p, q, e = int(p), int(q), int(e)

        if p <= 1 or q <= 1:
            raise ValueError("p dan q harus lebih besar dari 1!")

        if p == q:
            raise ValueError("p dan q tidak boleh sama!")

        n = p * q
        phi = (p - 1) * (q - 1)

        d = mod_inverse(e, phi)

        info = (
            f"✅ PASANGAN KUNCI BERHASIL DIBANGKITKAN\n"
            f"• Modulus (n = p × q)       : {n}\n"
            f"• Totient Euler φ(n)      : {phi}\n"
            f"• Kunci Publik PK (e, n)  : ({e}, {n})\n"
            f"• Kunci Privat SK (d, n)  : ({d}, {n})\n"
            f"• Bukti Invers e·d mod φ  : "
            f"({e} × {d}) mod {phi} = {(e*d)%phi}"
        )

        return info, e, d, n

    except Exception as err:
        return f"❌ Error: {err}", 0, 0, 0


# Fungsi Tab 2: Signing & QR Code
def sign_ijazah(nama, nim, ipk, umur, d, n):
    try:
        if int(n) == 0:
            return "❌ Generate kunci terlebih dahulu di Tab 1!", None, 0

        data = {
            "nama": nama,
            "nim": nim,
            "ipk": ipk,
            "umur": int(umur)
        }

        sha_hex, h = compute_digest(data, int(n))
        S = pow(h, int(d), int(n))

        payload = json.dumps(
            {"data": data, "signature": S},
            indent=2
        )

        qr_img = qrcode.make(
            json.dumps({"data": data, "signature": S})
        ).get_image()

        hasil = (
            f"1. SHA-256 Hex      : {sha_hex}\n"
            f"2. Digest h (mod n) : {h}\n"
            f"3. Signature (S)    : {S}\n\n"
            f"4. Payload JSON QR Code:\n{payload}"
        )

        return hasil, qr_img, S

    except Exception as err:
        return f"❌ Error: {err}", None, 0


# Fungsi Tab 3: Verifying & Uji Manipulasi
def verify_ijazah(nama, nim, ipk, umur, S, e, n):
    try:
        if int(n) == 0:
            return "❌ Generate kunci terlebih dahulu di Tab 1!"

        data = {
            "nama": nama,
            "nim": nim,
            "ipk": ipk,
            "umur": int(umur)
        }

        sha_hex, h_hitung = compute_digest(data, int(n))
        h_aksen = pow(int(S), int(e), int(n))

        if h_hitung == h_aksen:
            status = (
                "✅ VALID & OTENTIK (h = h'): "
                "Ijazah asli diterbitkan kampus dan isinya utuh!"
            )
        else:
            status = (
                "❌ DITOLAK / INVALID (h ≠ h'): "
                "Data ijazah telah dimanipulasi atau tanda tangan palsu!"
            )

        return (
            f"{status}\n\n"
            f"• Digest Hitung Ulang (h)       : {h_hitung}\n"
            f"• Dekripsi Signature (h'=S^e)   : {h_aksen}\n"
            f"• SHA-256 Hex Dokumen           : {sha_hex}"
        )

    except Exception as err:
        return f"❌ Error: {err}"


# Tampilan Aplikasi Gradio
with gr.Blocks(title="Verifikasi Ijazah Digital RSA") as demo:

    gr.Markdown(
        "# 🎓 Sistem Tanda Tangan & Verifikasi Ijazah Digital (RSA + SHA-256)"
    )

    gr.Markdown(
        "**Proyek UAS Kriptografi Kelas C — Kelompok 2**"
    )

    state_e = gr.State(731)
    state_d = gr.State(171635)
    state_n = gr.State(223427)

    # TAB 1
    with gr.Tab("1. Pembangkitan Kunci RSA"):

        with gr.Row():
            in_p = gr.Number(label="Bilangan Prima p", value=373)
            in_q = gr.Number(label="Bilangan Prima q", value=599)
            in_e = gr.Number(label="Eksponen Publik e", value=731)

        btn_gen = gr.Button(
            "Generate Kunci RSA",
            variant="primary"
        )

        out_key = gr.Textbox(
            label="Hasil Parameter Kunci",
            lines=6
        )

        btn_gen.click(
            gen_keys,
            [in_p, in_q, in_e],
            [out_key, state_e, state_d, state_n]
        )

    # TAB 2
    with gr.Tab("2. Penerbitan & Signing Ijazah"):

        with gr.Row():
            with gr.Column():
                in_nama = gr.Textbox(
                    label="Nama Wisudawan",
                    value="Fernandito Claudio Nenosaban"
                )

                in_nim = gr.Textbox(
                    label="NIM",
                    value="1462500045"
                )

                in_ipk = gr.Textbox(
                    label="IPK",
                    value="3.85"
                )

                in_umur = gr.Number(
                    label="Umur Wisudawan",
                    value=19
                )

                btn_sign = gr.Button(
                    "Tandatangani Ijazah (Sign)",
                    variant="primary"
                )

            with gr.Column():
                out_qr = gr.Image(
                    label="QR Code Ijazah Tertandatangani",
                    type="pil"
                )

        out_sign = gr.Textbox(
            label="Log Perhitungan Signing",
            lines=10
        )

        state_S = gr.Number(
            label="Nilai Signature S",
            value=0,
            visible=False
        )

        btn_sign.click(
            sign_ijazah,
            [in_nama, in_nim, in_ipk, in_umur, state_d, state_n],
            [out_sign, out_qr, state_S]
        )

    # TAB 3
    with gr.Tab("3. Verifikasi & Uji Manipulasi"):

        gr.Markdown(
            "💡 *Coba ubah umur dari 19 menjadi 20 untuk menguji Avalanche Effect!*"
        )

        with gr.Row():
            v_nama = gr.Textbox(
                label="Nama pada Ijazah",
                value="Fernandito Claudio Nenosaban"
            )

            v_nim = gr.Textbox(
                label="NIM pada Ijazah",
                value="1462500045"
            )

        with gr.Row():
            v_ipk = gr.Textbox(
                label="IPK pada Ijazah",
                value="3.85"
            )

            v_umur = gr.Number(
                label="Umur pada Ijazah",
                value=19
            )

            v_S = gr.Number(
                label="Nilai Signature (S) dari QR Code",
                value=0
            )

        state_S.change(
            lambda s: s,
            state_S,
            v_S
        )

        btn_ver = gr.Button(
            "Verifikasi Ijazah Sekarang",
            variant="primary"
        )

        out_ver = gr.Textbox(
            label="Hasil Verifikasi",
            lines=6
        )

        btn_ver.click(
            verify_ijazah,
            [v_nama, v_nim, v_ipk, v_umur, v_S, state_e, state_n],
            out_ver
        )

# Menjalankan aplikasi
if __name__ == "__main__":
    demo.launch()
