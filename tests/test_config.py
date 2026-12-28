"""Testes das constantes e dos caminhos do projeto."""

from eeg_imagetica import config


def test_raiz_do_projeto_contem_o_pyproject():
    """A raiz é calculada pela posição do arquivo; mover o módulo a quebraria."""
    assert (config.RAIZ_PROJETO / "pyproject.toml").is_file()


def test_gravacoes_e_rotulos_seguem_a_documentacao_da_base():
    """Trocar T1 por T2 inverteria os rótulos sem causar nenhum erro visível."""
    assert config.GRAVACOES == ("R04", "R08", "R12")
    assert config.EVENTOS["T1"] == "esquerda"
    assert config.EVENTOS["T2"] == "direita"
    assert config.EVENTOS_IMAGINACAO == ("T1", "T2")
