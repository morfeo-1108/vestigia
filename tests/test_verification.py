from forense.core.verification import Indicator, extract_indicators, verify_text


def kinds(text):
    return {(i.kind, i.value) for i in extract_indicators(text)}


def test_extrae_los_datos_verificables():
    text = (
        "El usuario abrio C:\\Users\\ana\\Documents\\nomina.xlsx el 2026-03-14T09:12:44Z desde "
        "192.168.1.25, visito https://example.org/login?a=1. y escribio a ana@example.com. "
        "Hash d41d8cd98f00b204e9800998ecf8427e. Persistencia en "
        "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Run y script en /home/ana/.config/run.sh. "
        "Fondos a 0x52908400098527886E0F7030069857D2E4169EE7."
    )
    assert kinds(text) == {
        ("ruta_windows", "C:\\Users\\ana\\Documents\\nomina.xlsx"),
        ("fecha_hora", "2026-03-14T09:12:44Z"),
        ("ipv4", "192.168.1.25"),
        ("url", "https://example.org/login?a=1"),
        ("correo", "ana@example.com"),
        ("md5", "d41d8cd98f00b204e9800998ecf8427e"),
        ("clave_registro", "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Run"),
        ("ruta_unix", "/home/ana/.config/run.sh"),
        ("direccion_eth", "0x52908400098527886E0F7030069857D2E4169EE7"),
    }


def test_no_confunde_versiones_con_ips_ni_parte_un_hash():
    assert kinds("version 1.2.3.4.5 y 999.1.1.1") == set()
    sha = "a" * 64
    assert kinds(f"hash {sha}") == {("sha256", sha)}


def test_dato_presente_y_dato_inventado(tmp_path):
    raw = tmp_path / "netscan.txt"
    raw.write_text("0x1a2b TCPv4 192.168.1.25:49712 203.0.113.9:443 ESTABLISHED chrome.exe\n")
    report = verify_text("Hubo conexion de 192.168.1.25 hacia 203.0.113.9 y 198.51.100.7.", {"netscan": raw})
    assert report.supported == (Indicator("ipv4", "192.168.1.25"), Indicator("ipv4", "203.0.113.9"))
    assert report.unsupported == (Indicator("ipv4", "198.51.100.7"),)
    assert not report.fully_supported
    located = report.results[0].locations[0]
    assert (located.source, located.encoding) == ("netscan", "utf-8")
    assert raw.read_bytes()[located.offset:located.offset + 12] == b"192.168.1.25"


def test_ip_al_final_de_una_frase_o_entre_signos():
    assert kinds("Origen: 10.1.2.3. Destino (10.4.5.6), puerto 10.7.8.9:443") == {
        ("ipv4", "10.1.2.3"), ("ipv4", "10.4.5.6"), ("ipv4", "10.7.8.9"),
    }


def test_un_digito_cambiado_se_detecta(tmp_path):
    raw = tmp_path / "out.txt"
    raw.write_text("sha256 " + "ab" * 32 + "\n")
    assert verify_text("hash " + "ab" * 32, {"o": raw}).fully_supported
    assert not verify_text("hash " + "ab" * 31 + "ac", {"o": raw}).fully_supported


def test_hashes_sin_distincion_de_mayusculas_y_salida_utf16(tmp_path):
    raw = tmp_path / "evtx.txt"
    raw.write_bytes("C:\\Windows\\Temp\\x.exe D41D8CD98F00B204E9800998ECF8427E".encode("utf-16-le"))
    report = verify_text("Se ejecuto C:\\Windows\\Temp\\x.exe (d41d8cd98f00b204e9800998ecf8427e)", {"e": raw})
    assert report.fully_supported
    assert {r.locations[0].encoding for r in report.results} == {"utf-16-le"}


def test_las_rutas_si_distinguen_mayusculas(tmp_path):
    raw = tmp_path / "o.txt"
    raw.write_text("/home/ana/Notas.txt")
    assert not verify_text("archivo /home/ana/notas.txt", {"o": raw}).fully_supported


def test_dato_que_cruza_el_limite_de_bloque(tmp_path, monkeypatch):
    import forense.core.verification as verification

    monkeypatch.setattr(verification, "CHUNK", 16)
    raw = tmp_path / "o.txt"
    raw.write_text("x" * 10 + "10.20.30.40" + "y" * 50 + "ana@example.com")
    assert verify_text("10.20.30.40 y ana@example.com", {"o": raw}).fully_supported


def test_busca_en_varias_fuentes(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    a.write_text("10.0.0.1")
    b.write_text("10.0.0.2")
    report = verify_text("10.0.0.1 y 10.0.0.2", {"a": a, "b": b})
    assert [r.locations[0].source for r in report.results] == ["a", "b"]


def test_un_texto_sin_datos_verificables_no_se_da_por_respaldado(tmp_path):
    raw = tmp_path / "o.txt"
    raw.write_text("nada")
    report = verify_text("El usuario actuo con intencion de ocultar informacion.", {"o": raw})
    assert report.results == () and not report.fully_supported
