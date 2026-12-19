import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(__file__))
import sigilo  # noqa: E402

VAZIA = sigilo.le_config("")


class TestaConfere(unittest.TestCase):
    def test_marca_de_sigilo_no_comeco_da_linha_falha(self):
        erros, _ = sigilo.confere(["aula.md"], {"aula.md": ["[sigilo: capacitador]", "texto"]}, VAZIA)
        self.assertEqual([a for a, _ in erros], ["aula.md"])

    def test_marca_citada_no_meio_da_frase_passa(self):
        linha = "Todo texto restrito começa com a linha `[sigilo: <cargo mínimo>]`."
        erros, _ = sigilo.confere(["spec.md"], {"spec.md": [linha]}, VAZIA)
        self.assertEqual(erros, [])

    def test_exportacao_de_planilha_falha_e_permitido_passa(self):
        erros, _ = sigilo.confere(["dados/membros.csv"], {}, VAZIA)
        self.assertEqual(len(erros), 1)
        config = sigilo.le_config('{"permitidos": ["testes/*"]}')
        erros, _ = sigilo.confere(["testes/falso.csv"], {}, config)
        self.assertEqual(erros, [])

    def test_bbcode_so_avisa(self):
        erros, avisos = sigilo.confere(["mensagens/01.bbcode"], {}, VAZIA)
        self.assertEqual((erros, len(avisos)), ([], 1))

    def test_caminho_proibido_falha(self):
        config = sigilo.le_config('{"proibidos": ["dados/real/*"]}')
        erros, _ = sigilo.confere(["dados/real/semana.json"], {}, config)
        self.assertEqual(len(erros), 1)

    def test_marcador_por_hash_pega_a_linha_sem_guardar_o_texto(self):
        linha = "Trecho inventado que so existe no conteudo restrito"
        config = sigilo.le_config('{"marcadores_sha256": ["%s"]}' % sigilo.hash_de(linha))
        erros, _ = sigilo.confere(["a.md"], {"a.md": ["  " + linha.upper() + "  "]}, config)
        self.assertEqual(len(erros), 1)
        self.assertNotIn("Trecho", erros[0][1])

    def test_marcador_curto_nao_conta(self):
        config = sigilo.le_config('{"marcadores_sha256": ["%s"]}' % sigilo.hash_de("curto"))
        erros, _ = sigilo.confere(["a.md"], {"a.md": ["curto"]}, config)
        self.assertEqual(erros, [])


class TestaGit(unittest.TestCase):
    def test_ponta_a_ponta_num_repositorio(self):
        script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sigilo.py")
        with tempfile.TemporaryDirectory() as d:
            def g(*a):
                return subprocess.run(["git", *a], cwd=d, check=True, capture_output=True, text=True).stdout.strip()
            g("init", "-q", "-b", "main")
            g("config", "user.email", "t@t")
            g("config", "user.name", "t")
            open(os.path.join(d, "README.md"), "w").write("oi\n")
            g("add", ".")
            g("commit", "-qm", "base")
            base = g("rev-parse", "HEAD")
            open(os.path.join(d, "aula.md"), "w").write("[sigilo: avaliador]\nconteudo\n")
            g("add", ".")
            g("commit", "-qm", "pr")
            r = subprocess.run([sys.executable, script, base], cwd=d, capture_output=True, text=True)
            self.assertEqual(r.returncode, 1)
            self.assertIn("::error file=aula.md::", r.stdout)
            self.assertNotIn("conteudo", r.stdout)


if __name__ == "__main__":
    unittest.main()
