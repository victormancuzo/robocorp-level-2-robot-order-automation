import os
import shutil

from robocorp import browser
from robocorp.tasks import task
from RPA.Archive import Archive
from RPA.HTTP import HTTP
from RPA.PDF import PDF
from RPA.Tables import Tables


@task
def encomendar_robos_RobotSpareBin():
    """
    Encomenda robôs da RobotSpareBin Industries Inc.
    Salva o recibo do pedido em HTML como um arquivo PDF.
    Salva a captura de tela do robô encomendado.
    Incorpora a captura de tela do robô ao recibo em PDF.
    Cria um arquivo ZIP com os recibos e as imagens.
    """
    browser.configure(slowmo=1250)

    abrir_site_pedido_de_robos()
    baixar_arquivo_csv()
    pedidos = obter_pedidos()

    for pedido in pedidos:
        preencher_enviar_formulario_pedidos(pedido)

    arquivar_recibos()
    limpar_diretorios()


def abrir_site_pedido_de_robos():
    """
    Navega até a URL fornecida e fecha o modal inicial.
    """
    browser.goto("https://robotsparebinindustries.com/#/robot-order")
    fechar_modal()


def fechar_modal():
    """
    Fecha o modal (pop-up) da página clicando no botão OK.
    """
    pagina = browser.page()
    # if pagina.query_selector("text=OK"):
    pagina.click("text=OK")


def baixar_arquivo_csv():
    """
    Baixa o arquivo CSV de pedidos através da URL fornecida.
    """
    http = HTTP()
    http.download(
        url="https://robotsparebinindustries.com/orders.csv",
        overwrite=True  # overwrite: Sobrescreve o arquivo, caso já exista
    )


def obter_pedidos():
    """
    Lê e retorna os dados de pedidos de robô do arquivo CSV.
    """
    csv = Tables()
    return csv.read_table_from_csv(
        "orders.csv",
        columns=["Order number", "Head", "Body", "Legs", "Address"]
    )


def preencher_enviar_formulario_pedidos(pedido):
    """
    Preenche o formulário de pedido de robôs utilizando os dados do arquivo CSV e envia o pedido.
    """
    pagina = browser.page()

    pagina.select_option("#head", pedido["Head"])
    pagina.click(f"input[id='id-body-{pedido["Body"]}']")
    pagina.fill(
        "input[placeholder='Enter the part number for the legs']",
        pedido["Legs"]
    )
    pagina.fill("#address", pedido["Address"])
    pagina.click("text=Preview")

    while True:
        pagina.click("#order")
        if pagina.query_selector("#order-another"):
            caminho_pdf = armazenar_pedido_como_pdf(pedido["Order number"])
            caminho_screenshot = capturar_screenshot_robo(
                pedido["Order number"])
            incorporar_screenshot_ao_pdf(caminho_screenshot, caminho_pdf)
            pagina.click("#order-another")
            fechar_modal()
            break

    # numero_pedido = pagina.locator(
    #     ".badge.badge-success").inner_text().split("-")[-1]
    # return numero_pedido


def armazenar_pedido_como_pdf(numero_pedido):
    """
    Salva o recibo do pedido mostrado na página para um arquivo PDF.
    """
    pagina = browser.page()
    html_pedido = pagina.locator("#receipt").inner_html()

    os.makedirs("output/recibos", exist_ok=True)
    caminho = f"output/recibos/Pedido nº {numero_pedido}.pdf"

    PDF().html_to_pdf(html_pedido, caminho)
    return caminho


def capturar_screenshot_robo(numero_pedido):
    """
    Realiza uma captura de tela da imagem de preview do robô.
    """
    pagina = browser.page()

    os.makedirs("output/screenshots", exist_ok=True)
    caminho = f"output/screenshots/Pedido nº {numero_pedido}.png"

    pagina.locator("#robot-preview-image").screenshot(path=caminho)
    return caminho


def incorporar_screenshot_ao_pdf(screenshot, pdf):
    """
    Une o screenshot do robô ao PDF correspondente do recibo.
    """
    PDF().add_watermark_image_to_pdf(
        image_path=screenshot,
        source_path=pdf,
        output_path=pdf
    )


def arquivar_recibos():
    """
    Arquiva todos os PDFs dos recibos em um único arquivo ZIP.
    """
    Archive().archive_folder_with_zip(
        "output/recibos",
        "output/recibos.zip"
        # "recibos.zip"
    )


def limpar_diretorios():
    """
    Remove os diretórios utilizados para armazenar os recibos e capturas de tela.
    """
    shutil.rmtree("output/recibos", ignore_errors=True)
    shutil.rmtree("output/screenshots", ignore_errors=True)
