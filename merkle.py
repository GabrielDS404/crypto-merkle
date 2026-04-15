import sys
import hashlib
import json

def sha256_bytes(data: bytes) -> bytes:
    return hashlib.sha256(data).digest()

def hash_folha(conteudo_arquivo: bytes) -> bytes:
    return sha256_bytes(conteudo_arquivo)

def hash_no_interno(esq_bytes: bytes, dir_bytes: bytes) -> bytes:
    concatenacao = esq_bytes + dir_bytes
    return sha256_bytes(concatenacao)

def comando_treegen(arquivos):
    hashes_folhas = []
    for arquivo in arquivos:
        try:
            with open(arquivo, "rb") as f:
                conteudo = f.read()
                hash_bytes = hash_folha(conteudo)
                hashes_folhas.append(hash_bytes)
        except FileNotFoundError:
            print(f"Erro: O arquivo {arquivo} não foi encontrado.")
            return

    if not hashes_folhas:
        print("Nenhum arquivo para processar.")
        return

    niveis = [hashes_folhas]

    while len(niveis[-1]) > 1:
        nivel_atual = niveis[-1]
        proximo_nivel = []
        
        if len(nivel_atual) % 2 != 0:
            nivel_atual.append(nivel_atual[-1])

        for i in range(0, len(nivel_atual), 2):
            esq = nivel_atual[i]
            dir = nivel_atual[i+1]
            hash_pai = hash_no_interno(esq, dir)
            proximo_nivel.append(hash_pai)
            
        niveis.append(proximo_nivel)

    raiz = niveis[-1][0]
    raiz_hex = raiz.hex()

    for index_arquivo, arquivo in enumerate(arquivos):
        proof = []
        indice_atual = index_arquivo

        for nivel in niveis[:-1]:
            if indice_atual % 2 == 0:
                posicao = "right"
                indice_irmao = indice_atual + 1
            else:
                posicao = "left"
                indice_irmao = indice_atual - 1

            hash_irmao = nivel[indice_irmao]
            proof.append({
                "position": posicao,
                "hash": hash_irmao.hex()
            })

            indice_atual = indice_atual // 2

        nome_arquivo_json = f"{arquivo}.merkle.json"
        dados_json = {
            "root": raiz_hex,
            "proof": proof
        }

        with open(nome_arquivo_json, "w", encoding="utf-8") as f:
            json.dump(dados_json, f, indent=2)
            
        print(f"Criado: {nome_arquivo_json}")


def comando_verify(arquivo, arquivo_json):
    try:
        with open(arquivo, "rb") as f:
            conteudo = f.read()
            hash_atual = hash_folha(conteudo)
    except FileNotFoundError:
        print(f"Erro: Arquivo {arquivo} não encontrado.")
        return

    try:
        with open(arquivo_json, "r", encoding="utf-8") as f:
            dados = json.load(f)
    except FileNotFoundError:
        print(f"Erro: Arquivo JSON {arquivo_json} não encontrado.")
        return

    raiz_esperada_hex = dados["root"]
    proof = dados["proof"]

    for etapa in proof:
        irmao_bytes = bytes.fromhex(etapa["hash"])
        
        if etapa["position"] == "left":
            hash_atual = hash_no_interno(irmao_bytes, hash_atual)
        else:
            hash_atual = hash_no_interno(hash_atual, irmao_bytes)

    raiz_calculada_hex = hash_atual.hex()
    
    if raiz_calculada_hex == raiz_esperada_hex:
        print("true")
    else:
        print("false")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Uso: python merkle.py <treegen|verify> [arquivos...]")
        sys.exit(1)

    comando = sys.argv[1]

    if comando == "treegen":
        if len(sys.argv) < 3:
            print("Uso: python merkle.py treegen <arquivo1> <arquivo2> ... <arquivoN>")
            sys.exit(1)
        arquivos_entrada = sys.argv[2:]
        comando_treegen(arquivos_entrada)

    elif comando == "verify":
        if len(sys.argv) != 4:
            print("Uso: python merkle.py verify <arquivo> <arquivo_merkle_json>")
            sys.exit(1)
        arquivo_alvo = sys.argv[2]
        arquivo_json_alvo = sys.argv[3]
        comando_verify(arquivo_alvo, arquivo_json_alvo)

    else:
        print("Comando desconhecido. Use 'treegen' ou 'verify'.")