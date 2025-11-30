import pandas as pd
import numpy as np
from datetime import datetime
import os

pd.set_option('display.max_columns', None)
pd.set_option('display.width', None)

class HigienizadorDados:
    def __init__(self):
        self.relatorio = {
            'registros_originais': {},
            'registros_duplicados': {},
            'registros_nulos': {},
            'registros_inconsistentes': {},
            'registros_finais': {},
            'transformacoes': []
        }
    
    def carregar_csv(self, arquivo):
        """Carrega arquivo CSV e registra informações iniciais"""
        print(f"\n{'='*60}")
        print(f"Carregando: {arquivo}")
        print(f"{'='*60}")
        
        df = pd.read_csv(arquivo)
        self.relatorio['registros_originais'][arquivo] = len(df)
        
        print(f"✓ Registros carregados: {len(df)}")
        print(f"✓ Colunas: {len(df.columns)}")
        print(f"✓ Memória: {df.memory_usage(deep=True).sum() / 1024:.2f} KB")
        
        return df
    
    def remover_duplicados(self, df, arquivo, subset=None):
        """Remove registros duplicados"""
        registros_antes = len(df)
        df_limpo = df.drop_duplicates(subset=subset, keep='first')
        duplicados = registros_antes - len(df_limpo)
        
        self.relatorio['registros_duplicados'][arquivo] = duplicados
        
        if duplicados > 0:
            percentual = (duplicados / registros_antes) * 100
            print(f"⚠ Duplicados removidos: {duplicados} ({percentual:.2f}%)")
            self.relatorio['transformacoes'].append(
                f"{arquivo}: Removidos {duplicados} registros duplicados ({percentual:.2f}%)"
            )
        else:
            print(f"✓ Nenhum duplicado encontrado")
        
        return df_limpo
    
    def tratar_valores_nulos(self, df, arquivo):
        """Identifica e trata valores nulos"""
        nulos_por_coluna = df.isnull().sum()
        total_nulos = nulos_por_coluna.sum()
        
        self.relatorio['registros_nulos'][arquivo] = int(total_nulos)
        
        if total_nulos > 0:
            print(f"\n⚠ Valores nulos encontrados:")
            for coluna, qtd in nulos_por_coluna[nulos_por_coluna > 0].items():
                percentual = (qtd / len(df)) * 100
                print(f"  - {coluna}: {qtd} ({percentual:.2f}%)")
                self.relatorio['transformacoes'].append(
                    f"{arquivo}: Coluna '{coluna}' com {qtd} nulos ({percentual:.2f}%)"
                )
        else:
            print(f"✓ Nenhum valor nulo encontrado")
        
        return df
    
    def padronizar_datas(self, df, colunas_data):
        """Padroniza formato de datas"""
        for coluna in colunas_data:
            if coluna in df.columns:
                try:
                    # Tenta converter para datetime
                    df[coluna] = pd.to_datetime(df[coluna], errors='coerce')
                    
                    # Conta quantos valores não puderam ser convertidos
                    invalidos = df[coluna].isnull().sum()
                    if invalidos > 0:
                        print(f"⚠ {coluna}: {invalidos} datas inválidas convertidas para NaT")
                    else:
                        print(f"✓ {coluna}: Padronizada com sucesso")
                    
                    self.relatorio['transformacoes'].append(
                        f"Coluna '{coluna}' padronizada para formato datetime"
                    )
                except Exception as e:
                    print(f"✗ Erro ao padronizar {coluna}: {str(e)}")
        
        return df
    
    def padronizar_numericos(self, df, colunas_numericas):
        """Padroniza valores numéricos"""
        for coluna in colunas_numericas:
            if coluna in df.columns:
                try:
                    # Converte para numérico
                    df[coluna] = pd.to_numeric(df[coluna], errors='coerce')
                    
                    # Verifica valores negativos (não deveria haver)
                    negativos = (df[coluna] < 0).sum()
                    if negativos > 0:
                        print(f"⚠ {coluna}: {negativos} valores negativos encontrados")
                        df.loc[df[coluna] < 0, coluna] = np.nan
                    
                    print(f"✓ {coluna}: Padronizada como numérica")
                    
                except Exception as e:
                    print(f"✗ Erro ao padronizar {coluna}: {str(e)}")
        
        return df
    
    def validar_consistencia(self, df, arquivo, validacoes):
        """Valida consistência dos dados"""
        inconsistencias = 0
        
        for nome_validacao, condicao in validacoes.items():
            try:
                invalidos = condicao(df)
                if invalidos > 0:
                    inconsistencias += invalidos
                    print(f"⚠ {nome_validacao}: {invalidos} registros inconsistentes")
                    self.relatorio['transformacoes'].append(
                        f"{arquivo}: {nome_validacao} - {invalidos} inconsistências"
                    )
            except Exception as e:
                print(f"✗ Erro na validação '{nome_validacao}': {str(e)}")
        
        self.relatorio['registros_inconsistentes'][arquivo] = inconsistencias
        
        if inconsistencias == 0:
            print(f"✓ Todas as validações passaram")
        
        return df
    
    def salvar_limpo(self, df, arquivo_original):
        """Salva arquivo limpo"""
        nome_limpo = arquivo_original.replace('.csv', '_limpo.csv')
        df.to_csv(nome_limpo, index=False, encoding='utf-8')
        
        self.relatorio['registros_finais'][arquivo_original] = len(df)
        
        print(f"\n✓ Arquivo salvo: {nome_limpo}")
        print(f"✓ Registros finais: {len(df)}")
        
        return nome_limpo
    
    def gerar_relatorio(self):
        """Gera relatório final de higienização"""
        print(f"\n{'='*60}")
        print("RELATÓRIO DE HIGIENIZAÇÃO E PADRONIZAÇÃO")
        print(f"{'='*60}")
        print(f"Data/Hora: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        print(f"\n{'─'*60}")
        print("RESUMO POR ARQUIVO")
        print(f"{'─'*60}")
        
        for arquivo in self.relatorio['registros_originais'].keys():
            original = self.relatorio['registros_originais'][arquivo]
            final = self.relatorio['registros_finais'].get(arquivo, 0)
            duplicados = self.relatorio['registros_duplicados'].get(arquivo, 0)
            nulos = self.relatorio['registros_nulos'].get(arquivo, 0)
            inconsistentes = self.relatorio['registros_inconsistentes'].get(arquivo, 0)
            
            print(f"\n{arquivo}:")
            print(f"  Registros originais: {original}")
            print(f"  Duplicados removidos: {duplicados} ({(duplicados/original*100):.2f}%)")
            print(f"  Valores nulos: {nulos}")
            print(f"  Inconsistências: {inconsistentes}")
            print(f"  Registros finais: {final} ({(final/original*100):.2f}%)")
        
        print(f"\n{'─'*60}")
        print("TRANSFORMAÇÕES REALIZADAS")
        print(f"{'─'*60}")
        
        for i, transformacao in enumerate(self.relatorio['transformacoes'], 1):
            print(f"{i}. {transformacao}")
        
        # Salva relatório em arquivo
        with open('relatorio_higienizacao.txt', 'w', encoding='utf-8') as f:
            f.write("="*60 + "\n")
            f.write("RELATÓRIO DE HIGIENIZAÇÃO E PADRONIZAÇÃO\n")
            f.write("="*60 + "\n")
            f.write(f"Data/Hora: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
            
            f.write("RESUMO POR ARQUIVO\n")
            f.write("-"*60 + "\n")
            for arquivo in self.relatorio['registros_originais'].keys():
                original = self.relatorio['registros_originais'][arquivo]
                final = self.relatorio['registros_finais'].get(arquivo, 0)
                duplicados = self.relatorio['registros_duplicados'].get(arquivo, 0)
                nulos = self.relatorio['registros_nulos'].get(arquivo, 0)
                inconsistentes = self.relatorio['registros_inconsistentes'].get(arquivo, 0)
                
                f.write(f"\n{arquivo}:\n")
                f.write(f"  Registros originais: {original}\n")
                f.write(f"  Duplicados removidos: {duplicados} ({(duplicados/original*100):.2f}%)\n")
                f.write(f"  Valores nulos: {nulos}\n")
                f.write(f"  Inconsistências: {inconsistentes}\n")
                f.write(f"  Registros finais: {final} ({(final/original*100):.2f}%)\n")
            
            f.write("\nTRANSFORMAÇÕES REALIZADAS\n")
            f.write("-"*60 + "\n")
            for i, transformacao in enumerate(self.relatorio['transformacoes'], 1):
                f.write(f"{i}. {transformacao}\n")
        
        print(f"\n✓ Relatório salvo em: relatorio_higienizacao.txt")


def main():
    """Função principal de execução"""
    higienizador = HigienizadorDados()
    
    print("="*60)
    print("HIGIENIZAÇÃO E PADRONIZAÇÃO DE DADOS")
    print("Gestão de Resíduos Sólidos")
    print("="*60)
    
    # 1. DADOS MANIFESTOS COMPLETO
    df_manifestos = higienizador.carregar_csv('dados_manifestos_completo.csv')
    df_manifestos = higienizador.remover_duplicados(
        df_manifestos, 
        'dados_manifestos_completo.csv',
        subset=['manifesto_id', 'item_id']
    )
    df_manifestos = higienizador.padronizar_datas(
        df_manifestos,
        ['data_emissao', 'data_recebimento']
    )
    df_manifestos = higienizador.padronizar_numericos(
        df_manifestos,
        ['quantidade_original', 'quantidade_toneladas']
    )
    df_manifestos = higienizador.tratar_valores_nulos(df_manifestos, 'dados_manifestos_completo.csv')
    
    # Validações específicas
    validacoes_manifestos = {
        'Quantidade negativa': lambda df: (df['quantidade_toneladas'] < 0).sum(),
        'Data emissão futura': lambda df: (df['data_emissao'] > datetime.now()).sum(),
        'Data recebimento antes emissão': lambda df: (df['data_recebimento'] < df['data_emissao']).sum()
    }
    df_manifestos = higienizador.validar_consistencia(
        df_manifestos, 
        'dados_manifestos_completo.csv',
        validacoes_manifestos
    )
    higienizador.salvar_limpo(df_manifestos, 'dados_manifestos_completo.csv')
    
    # 2. FREQUÊNCIA DE COLETAS
    df_frequencia = higienizador.carregar_csv('frequencia_coletas.csv')
    df_frequencia = higienizador.remover_duplicados(
        df_frequencia,
        'frequencia_coletas.csv',
        subset=['gerador_id']
    )
    df_frequencia = higienizador.padronizar_datas(
        df_frequencia,
        ['primeira_coleta', 'ultima_coleta']
    )
    df_frequencia = higienizador.padronizar_numericos(
        df_frequencia,
        ['total_coletas', 'dias_periodo', 'coletas_por_mes']
    )
    df_frequencia = higienizador.tratar_valores_nulos(df_frequencia, 'frequencia_coletas.csv')
    higienizador.salvar_limpo(df_frequencia, 'frequencia_coletas.csv')
    
    # 3. TEMPO GERAÇÃO DESTINAÇÃO
    df_tempo = higienizador.carregar_csv('tempo_geracao_destinacao.csv')
    df_tempo = higienizador.remover_duplicados(
        df_tempo,
        'tempo_geracao_destinacao.csv',
        subset=['manifesto_id']
    )
    df_tempo = higienizador.padronizar_datas(
        df_tempo,
        ['data_emissao', 'data_recebimento']
    )
    df_tempo = higienizador.padronizar_numericos(
        df_tempo,
        ['dias_ate_destinacao', 'total_toneladas']
    )
    df_tempo = higienizador.tratar_valores_nulos(df_tempo, 'tempo_geracao_destinacao.csv')
    
    # Validações específicas
    validacoes_tempo = {
        'Dias negativos': lambda df: (df['dias_ate_destinacao'] < 0).sum(),
        'Dias muito altos (>180)': lambda df: (df['dias_ate_destinacao'] > 180).sum()
    }
    df_tempo = higienizador.validar_consistencia(
        df_tempo,
        'tempo_geracao_destinacao.csv',
        validacoes_tempo
    )
    higienizador.salvar_limpo(df_tempo, 'tempo_geracao_destinacao.csv')
    
    # 4. VOLUME POR CIDADE
    df_cidade = higienizador.carregar_csv('volume_por_cidade.csv')
    df_cidade = higienizador.remover_duplicados(
        df_cidade,
        'volume_por_cidade.csv',
        subset=['cod_ibge']
    )
    df_cidade = higienizador.padronizar_numericos(
        df_cidade,
        ['total_geradores', 'total_manifestos', 'total_toneladas', 
         'media_toneladas_por_coleta', 'tipos_residuos_diferentes']
    )
    df_cidade = higienizador.tratar_valores_nulos(df_cidade, 'volume_por_cidade.csv')
    higienizador.salvar_limpo(df_cidade, 'volume_por_cidade.csv')
    
    # 5. RESÍDUOS POR TIPO
    df_residuos = higienizador.carregar_csv('residuos_por_tipo.csv')
    df_residuos = higienizador.remover_duplicados(
        df_residuos,
        'residuos_por_tipo.csv',
        subset=['codigo_residuo']
    )
    df_residuos = higienizador.padronizar_numericos(
        df_residuos,
        ['total_manifestos', 'total_geradores', 'total_toneladas',
         'media_toneladas', 'minimo_toneladas', 'maximo_toneladas', 'desvio_padrao_toneladas']
    )
    df_residuos = higienizador.tratar_valores_nulos(df_residuos, 'residuos_por_tipo.csv')
    higienizador.salvar_limpo(df_residuos, 'residuos_por_tipo.csv')
    
    # 6. SÉRIE TEMPORAL MENSAL
    df_temporal = higienizador.carregar_csv('serie_temporal_mensal.csv')
    df_temporal = higienizador.remover_duplicados(
        df_temporal,
        'serie_temporal_mensal.csv',
        subset=['ano_mes']
    )
    df_temporal = higienizador.padronizar_numericos(
        df_temporal,
        ['ano', 'mes', 'total_manifestos', 'geradores_ativos',
         'total_toneladas', 'media_toneladas_por_manifesto']
    )
    df_temporal = higienizador.tratar_valores_nulos(df_temporal, 'serie_temporal_mensal.csv')
    higienizador.salvar_limpo(df_temporal, 'serie_temporal_mensal.csv')
    
    # Gera relatório final
    higienizador.gerar_relatorio()
    
    print(f"\n{'='*60}")
    print("✓ PROCESSO CONCLUÍDO COM SUCESSO!")
    print(f"{'='*60}")
    print("\nArquivos gerados:")
    print("  - *_limpo.csv (6 arquivos)")
    print("  - relatorio_higienizacao.txt")


if __name__ == "__main__":
    main()
