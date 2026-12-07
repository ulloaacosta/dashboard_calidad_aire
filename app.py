import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from scipy import stats

# --- CONFIGURACIÓN DE LA PÁGINA ---
st.set_page_config(page_title='Calidad del aire en Colombia', layout='wide')
st.title('Calidad del aire en Colombia: Análisis de PM2.5')
st.caption('Dashboard interactivo — Víctor Alfonso Ulloa Acosta, Grupo 29, UNAD')

# --- CARGA Y LIMPIEZA DE DATOS ---
@st.cache_data
def cargar_datos():
    df = pd.read_csv('dataset.csv', dtype=str)
    
    def limpiar_numero(x):
        if pd.isna(x): return None
        x = str(x).strip()
        if ',' in x and '.' not in x:
            x = x.replace(',', '.')
        else:
            x = x.replace(',', '')
        try: return float(x)
        except: return None
    
    columnas_num = ['Promedio', 'No. de datos', 'Excedencias limite actual', 
                    'Porcentaje excedencias limite actual', 'Mediana', 'Máximo', 'Mínimo']
    for col in columnas_num:
        if col in df.columns:
            df[col] = df[col].apply(limpiar_numero)
            
    if 'Variable' in df.columns:
        df = df[df['Variable'] == 'PM2.5'].dropna(subset=['Promedio']).copy()
    
    if 'Año' in df.columns:
        df['Año'] = df['Año'].astype(str).str.replace(',', '').astype(float).astype(int)
    return df

df = cargar_datos()

# --- FILTROS DE LA BARRA LATERAL ---
with st.sidebar:
    st.header('Filtros')
    col_cat = 'Autoridad Ambiental'
    col_num = 'Promedio'
    
    if col_cat in df.columns and len(df) > 0:
        autoridades = sorted(df[col_cat].dropna().unique())
        autoridad = st.selectbox('Selecciona autoridad ambiental:', autoridades)
    else:
        autoridad = None

    if col_num in df.columns and len(df) > 0:
        pm_min, pm_max = float(df[col_num].min()), float(df[col_num].max())
        if pm_min != pm_max:
            rango_pm = st.slider('Rango de PM2.5 promedio:', pm_min, pm_max, (pm_min, pm_max))
        else:
            rango_pm = (pm_min, pm_max)
    else:
        rango_pm = (0, 0)

if autoridad and col_cat in df.columns:
    df_filtrado = df[(df[col_cat] == autoridad) & (df[col_num].between(*rango_pm))]
else:
    df_filtrado = df

# --- EXPLORACIÓN DE DATOS ---
st.subheader('Exploración de datos')
col1, col2, col3 = st.columns(3)
col1.metric('Registros', len(df_filtrado))
col2.metric('Media PM2.5', round(df_filtrado[col_num].mean(), 2) if len(df_filtrado) else 0)
col3.metric('Desv. estándar PM2.5', round(df_filtrado[col_num].std(), 2) if len(df_filtrado) > 1 else 0)

cols_mostrar = [c for c in ['Autoridad Ambiental','Estación','Año','Promedio','No. de datos'] if c in df_filtrado.columns]
st.dataframe(df_filtrado[cols_mostrar])

# --- VISUALIZACIONES ---
st.subheader('Visualizaciones')

if len(df_filtrado) > 0:
    # Gráfico 1
    fig1, ax1 = plt.subplots()
    sns.histplot(df_filtrado[col_num].dropna(), ax=ax1, kde=True, color='steelblue')
    ax1.set_title('Distribución de PM2.5')
    ax1.set_xlabel('PM2.5 promedio anual (µg/m³)')
    st.pyplot(fig1)

    # Gráfico 2
    if 'Estación' in df_filtrado.columns:
        top_est = df_filtrado.groupby('Estación')[col_num].mean().nlargest(10)
        fig2, ax2 = plt.subplots()
        sns.barplot(x=top_est.values, y=top_est.index, ax=ax2, palette='viridis')
        ax2.set_title('Top 10 estaciones con mayor PM2.5')
        st.pyplot(fig2)

    # Gráfico 3
    if 'Año' in df_filtrado.columns:
        fig3, ax3 = plt.subplots()
        sns.lineplot(data=df_filtrado, x='Año', y=col_num, marker='o', ax=ax3)
        ax3.set_title('Evolución de PM2.5 por año')
        st.pyplot(fig3)

# --- VALIDACIÓN ESTADÍSTICA ---
st.subheader('Validación estadística')
if autoridad and col_cat in df.columns:
    grupo_sel = df[df[col_cat] == autoridad][col_num].dropna()
    grupo_resto = df[df[col_cat] != autoridad][col_num].dropna()
    
    if len(grupo_sel) > 1 and len(grupo_resto) > 1:
        t_stat, p_valor = stats.ttest_ind(grupo_sel, grupo_resto, equal_var=False)
        st.write(f'**Prueba t de Student** — estadístico: {t_stat:.3f}, p-valor: {p_valor:.4f}')
        if p_valor < 0.05:
            st.success('Diferencia estadísticamente significativa.')
        else:
            st.info('No hay diferencia significativa.')

# --- HALLAZGOS ---
st.subheader('Hallazgos')
st.markdown("""
**¿Qué analicé?** Los promedios anuales de PM2.5 en Colombia por autoridad ambiental.

**¿Qué encontré?** Algunas estaciones tienen concentraciones notablemente más altas; hay variación entre años y autoridades.

**¿Qué significa?** Las zonas con más PM2.5 tienen mayor riesgo respiratorio.

**¿Qué se recomendaría?** Priorizar monitoreo y mitigación en las estaciones con mayores niveles.
""")
