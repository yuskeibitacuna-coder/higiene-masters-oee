import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px

# Configuración de la página del Dashboard
st.set_page_config(page_title="Dashboard Inteligencia Operacional 4.0 - Higiene Masters", layout="wide")

st.title("📊 Dashboard de Inteligencia Operacional OEE Predictivo")
st.markdown("### Transparencia Total - Planta de Suavizante 'Higiene Masters' ")
st.write("Detección en tiempo real de anomalías operativas mediante sensores IIoT de borde[cite: 303, 373].")

# --- 1. SIMULACIÓN DE DATOS INDUSTRIALES (Basado en el documento técnico) ---
@st.cache_data
def generar_datos_planta():
    np.random.seed(42)
    registros = 200
    
    # Identificadores operativos
    turnos = ['Mañana', 'Tarde', 'Noche']
    operarios_quimicos = ['Químico_Carlos', 'Químico_Elena', 'Químico_Andrés']
    ayudantes = ['Ayudante_Juan', 'Ayudante_Luis', 'Ayudante_Sofía']
    
    data = []
    for i in range(registros):
        turno = np.random.choice(turnos)
        quimico = np.random.choice(operarios_quimicos)
        ayudante = np.random.choice(ayudantes)
        
        # Variables de los sensores según las distribuciones probabilísticas del documento
        t_limpieza = np.random.normal(38.03, 3) / 60  # Normal en segundos -> convertido a minutos [cite: 384, 385]
        t_fallas = np.random.exponential(scale=1.5)     # Exponencial (paradas imprevistas) [cite: 389, 390]
        
        # Ciclo Humano PERT (min: 5.54, moda: 6.76, max: 8.76) [cite: 400, 401, 402]
        t_humano = np.random.beta(2, 5) * (8.76 - 5.54) + 5.54 
        
        # Variación de RPM (Triangular: 85%, 100%, 102%) [cite: 406, 407, 408]
        rpm_perf = np.random.triangular(85, 100, 102) 
        
        # Simulación de anomalías específicas en sensores de raíz
        sensor_anomalia = "Ninguno"
        if t_fallas > 3.0:  # Condición de disparo de alerta en documento (>3 min parados) 
            sensor_anomalia = np.random.choice(["Sensor Corriente Batidora (Sobrecarga)", "Sensor Proximidad Inductivo (Descalibrado)"])
        elif t_humano > 7.8:
            sensor_anomalia = np.random.choice(["Báscula IoT (Retraso Pesaje Concentrado)", "Sensor Ultrasónico (Llenado Lento de Agua)"])
        elif rpm_perf < 90:
            sensor_anomalia = "Tacómetro Digital (Caída de RPM por Viscosidad)"
            
        # Cálculos de OEE base por registro
        disponibilidad = max(60, (100 - (t_fallas * 8)))  # Escala de simulación
        rendimiento = rpm_perf
        calidad = 100 - (0.011 * (100 - rpm_perf)**2) if rpm_perf < 100 else 99.5 # Penalización cuadrática [cite: 144]
        
        # Filtros aleatorios por desempeño humano
        if quimico == 'Químico_Andrés' and np.random.rand() > 0.6:
            t_humano += 1.2  # Simulamos fatiga o ineficiencia
            rendimiento -= 8
            
        oee = (disponibilidad / 100) * (rendimiento / 100) * (calidad / 100) * 100
        
        data.append({
            "ID_Lote": f"LOTE-{1000+i}",
            "Turno": turno,
            "Químico": quimico,
            "Ayudante": ayudante,
            "OEE": round(oee, 2),
            "Disponibilidad": round(disponibilidad, 2),
            "Rendimiento": round(rendimiento, 2),
            "Calidad": round(calidad, 2),
            "Tiempo_Humano_Min": round(t_humano, 2),
            "Fallas_Min": round(t_fallas, 2),
            "Sensor_Critico": sensor_anomalia
        })
        
    return pd.DataFrame(data)

df = generar_datos_planta()

# --- 2. NIVEL 1: ESTRATÉGICO (Métricas Globales de Planta) ---
oee_global = df["OEE"].mean()

# Sistema de Alertas por Semáforo según umbral del documento (<70% es crítico/rojo) 
if oee_global >= 85:
    color_semaforo = "🟢 VERDE (Clase Mundial)"
elif oee_global >= 70:
    color_semaforo = "🟡 AMARILLO (Alerta Operativa)"
else:
    color_semaforo = "🔴 ROJO (Estado Crítico - Requiere Acción CMM 4.0)" [cite: 185, 187]

col1, col2, col3, col4 = st.columns(4)
col1.metric("OEE Promedio Global", f"{oee_global:.2f}%")
col2.metric("Estado del Sistema", color_semaforo)
col3.metric("Lotes Totales Auditados", len(df))
col4.metric("Objetivo Estratégico", "85.00%")

st.markdown("---")

# --- 3. NIVEL 2: TÁCTICO (Filtros dinámicos interactivos - DRILL-DOWN) ---
st.subheader("🔍 Módulo de Navegación Operativa (Drill-Down)")
st.write("Haz clic en los filtros para simular la navegación del gerente hasta la causa raíz del problema.")

col_f1, col_f2 = st.columns(2)
with col_f1:
    turno_seleccionado = st.selectbox("1. Filtrar por Turno de Trabajo:", ["Todos"] + list(df["Turno"].unique()))
with col_f2:
    quimico_seleccionado = st.selectbox("2. Filtrar por Personal Químico en Turno:", ["Todos"] + list(df["Químico"].unique()))

# Aplicación jerárquica del filtro dinámico
df_filtrado = df.copy()
if turno_seleccionado != "Todos":
    df_filtrado = df_filtrado[df_filtrado["Turno"] == turno_seleccionado]
if quimico_seleccionado != "Todos":
    df_filtrado = df_filtrado[df_filtrado["Químico"] == quimico_seleccionado]

# Gráfico interactivo de los lotes bajo ese filtro
fig_oee = px.bar(
    df_filtrado, x="ID_Lote", y="OEE", color="OEE",
    title="Desglose de OEE por Lote en el Filtro Seleccionado",
    color_continuous_scale=["#FF4B4B", "#F1C40F", "#2ECC71"],
    range_color=[50, 100]
)
# Línea guía de umbral crítico (70%) 
fig_oee.add_hline(y=70, line_dash="dash", line_color="red", annotation_text="Umbral Crítico (70%) ")
st.plotly_chart(fig_oee, use_container_width=True)

# --- 4. NIVEL 3 & 4: OPERATIVO Y RAÍZ (Análisis de Causa Raíz de Anomalías) ---
st.subheader("🛠️ Nivel Raíz: Transparencia de Sensores IIoT y Operarios")
st.write("El sistema detecta automáticamente qué componente de hardware o desviación de tiempo humano está afectando el OEE[cite: 368, 369, 373].")

# Filtrar solo registros que cayeron en la zona de peligro (OEE < 70) para facilitar la auditoría de fallas 
alertas_criticas = df_filtrado[df_filtrado["OEE"] < 70]

if not alertas_criticas.empty:
    st.error(f"⚠️ Se encontraron {len(alertas_criticas)} lotes con anomalías bajo el filtro seleccionado.")
    
    # Gráfico de Pareto/Frecuencia de los sensores que gatillaron la alerta
    fig_anomalias = px.histogram(
        alertas_criticas, x="Sensor_Critico", 
        title="Sensores IIoT Específicos Reportando Anomalías (Causa Raíz)",
        color="Sensor_Critico",
        labels={"Sensor_Critico": "Sensor de Planta Defectuoso / Alerta"}
    )
    st.plotly_chart(fig_anomalias, use_container_width=True)
    
    # Tabla interactiva con el detalle auditable (Trazabilidad Extremo a Extremo) [cite: 107, 368]
    st.write("📋 **Lista Maestra de Evidencia Digital Anti-Maquillaje (Solo Lectura)[cite: 109, 113]:**")
    st.dataframe(
        alertas_criticas[["ID_Lote", "Turno", "Químico", "Ayudante", "OEE", "Disponibilidad", "Rendimiento", "Calidad", "Tiempo_Humano_Min", "Fallas_Min", "Sensor_Critico"]],
        use_container_width=True
    )
else:
    st.success("🟢 ¡Excelente! No hay anomalías ni sensores reportando fallas bajo los filtros seleccionados.")

# --- FOOTER METODOLÓGICO ---
st.markdown("---")
st.info("💡 **Lógica CMM 4.0 Integrada:** Cuando un lote cruza el umbral crítico de <70%, el gateway IIoT despacha un protocolo de 'Sprint de Mejora' automatizado al dispositivo móvil del técnico asignado[cite: 185, 186, 187].")
