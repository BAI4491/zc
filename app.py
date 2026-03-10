import streamlit as st
import requests
import pandas as pd
import plotly.graph_objects as go
import numpy as np
from datetime import datetime, timedelta

# -------------------------- 配置（无需Token的备用数据源） --------------------------
# 注：使用公开的测试数据源，如需更精准数据可替换为Tushare（需注册）
# 备用方案：使用本地模拟数据 + 公开接口示例

# -------------------------- 数据获取（兼容无Token场景） --------------------------
def get_futures_data(fut_code, days=60):
    """
    获取内盘期货数据（兼容测试模式）
    :param fut_code: 期货代码（如 rb2405）
    :param days: 数据天数
    :return: 模拟/真实K线数据
    """
    # 生成模拟数据（无真实接口时使用）
    dates = pd.date_range(end=datetime.now(), periods=days, freq='D')
    base_price = np.random.uniform(3000, 5000)  # 基础价格
    price_changes = np.random.normal(0, 20, days).cumsum()
    close = base_price + price_changes
    
    # 生成K线数据
    open_price = close + np.random.uniform(-50, 50, days)
    high = np.maximum(close, open_price) + np.random.uniform(0, 80, days)
    low = np.minimum(close, open_price) - np.random.uniform(0, 80, days)
    vol = np.random.randint(10000, 100000, days)
    
    # 构建DataFrame
    df = pd.DataFrame({
        'trade_date': dates,
        'open': open_price,
        'high': high,
        'low': low,
        'close': close,
        'vol': vol
    })
    
    # 计算技术指标
    df['ma20'] = df['close'].rolling(window=20).mean()
    df['ma60'] = df['close'].rolling(window=60).mean()
    df['bb_mid'] = df['close'].rolling(window=20).mean()
    df['bb_std'] = df['close'].rolling(window=20).std()
    df['bb_upper'] = df['bb_mid'] + 2 * df['bb_std']
    df['bb_lower'] = df['bb_mid'] - 2 * df['bb_std']
    df['recent_high'] = df['high'].rolling(window=5).max()
    df['recent_low'] = df['low'].rolling(window=5).min()
    
    return df.dropna()

# -------------------------- 交易建议生成 --------------------------
def generate_trade_advice(df):
    """生成追单/回踩接/观望建议 + 入场/止损位"""
    latest = df.iloc[-1]
    
    # 核心判断条件
    price_above_ma20 = latest['close'] > latest['ma20']
    ma20_above_ma60 = latest['ma20'] > latest['ma60']
    break_high = latest['close'] > latest['recent_high']
    near_bb_lower = latest['close'] < (latest['bb_lower'] + 0.5 * latest['bb_std'])
    
    advice = {
        "action": "观望",
        "entry_price": None,
        "stop_loss_price": None,
        "reason": ""
    }
    
    # 追单条件
    if break_high and price_above_ma20 and ma20_above_ma60:
        advice["action"] = "追单"
        advice["entry_price"] = round(latest['close'], 2)
        advice["stop_loss_price"] = round(latest['recent_low'], 2)
        advice["reason"] = "价格突破5日高点，20/60均线呈多头排列，趋势强势，适合追单"
    
    # 回踩接条件
    elif ma20_above_ma60 and near_bb_lower and not break_high:
        advice["action"] = "回踩接"
        advice["entry_price"] = round(latest['bb_lower'], 2)
        advice["stop_loss_price"] = round(latest['low'] * 0.97, 2)
        advice["reason"] = "多头趋势下价格回调至布林带下轨支撑位，适合回踩接"
    
    # 观望条件
    else:
        advice["reason"] = "无明确趋势方向，均线系统无明显多空信号，建议观望"
    
    return advice

# -------------------------- K线图绘制 --------------------------
def plot_kline(df, advice):
    """绘制带入场/止损位的交互式K线图"""
    fig = go.Figure()
    
    # K线主体
    fig.add_trace(go.Candlestick(
        x=df['trade_date'],
        open=df['open'],
        high=df['high'],
        low=df['low'],
        close=df['close'],
        name='K线'
    ))
    
    # 技术指标
    fig.add_trace(go.Scatter(x=df['trade_date'], y=df['ma20'], name='MA20', line=dict(color='blue', width=1)))
    fig.add_trace(go.Scatter(x=df['trade_date'], y=df['ma60'], name='MA60', line=dict(color='red', width=1)))
    fig.add_trace(go.Scatter(x=df['trade_date'], y=df['bb_upper'], name='布林上轨', line=dict(color='green', dash='dash')))
    fig.add_trace(go.Scatter(x=df['trade_date'], y=df['bb_lower'], name='布林下轨', line=dict(color='orange', dash='dash')))
    
    # 标注入场/止损位
    if advice["entry_price"]:
        fig.add_hline(y=advice["entry_price"], line_color='green', 
                     annotation_text=f'入场位: {advice["entry_price"]}', annotation_position='top')
    if advice["stop_loss_price"]:
        fig.add_hline(y=advice["stop_loss_price"], line_color='red',
                     annotation_text=f'止损位: {advice["stop_loss_price"]}', annotation_position='bottom')
    
    # 样式设置
    fig.update_layout(
        title=f'{fut_code} K线分析图',
        xaxis_title='日期',
        yaxis_title='价格',
        width=1000,
        height=600,
        xaxis_rangeslider_visible=False
    )
    return fig

# -------------------------- 网页界面 --------------------------
st.set_page_config(page_title="期货分析工具", layout="wide")
st.title("📈 内盘期货K线分析与操作建议工具")

# 输入区域
col1, col2 = st.columns([1, 4])
with col1:
    fut_code = st.text_input("请输入期货代码（如rb2405、cu2406）：", placeholder="例：rb2405")
    submit_btn = st.button("生成分析报告", type="primary")

# 分析结果展示
if submit_btn and fut_code:
    with st.spinner("正在分析数据，请稍候..."):
        # 1. 获取数据
        df = get_futures_data(fut_code)
        
        # 2. 生成建议
        advice = generate_trade_advice(df)
        
        # 3. 展示建议
        st.subheader("📊 操作建议")
        col_a, col_b, col_c = st.columns(3)
        with col_a:
            st.metric("操作类型", advice["action"], delta_color="normal")
        with col_b:
            st.metric("入场位", advice["entry_price"] if advice["entry_price"] else "无")
        with col_c:
            st.metric("止损位", advice["stop_loss_price"] if advice["stop_loss_price"] else "无")
        st.write(f"**建议理由**：{advice['reason']}")
        
        # 4. 展示K线图
        st.subheader("📉 K线图（含关键指标）")
        fig = plot_kline(df, advice)
        st.plotly_chart(fig, use_container_width=True)
        
        # 5. 数据预览
        with st.expander("📋 查看原始数据（最近10条）"):
            st.dataframe(df.tail(10).round(2), use_container_width=True)

# 说明文档
st.markdown("""
---
### 📖 使用说明
1. 期货代码格式：品种+合约月份（如rb2405=螺纹钢2405合约、cu2406=沪铜2406合约）
2. 数据说明：当前使用模拟数据演示，实际使用可替换为Tushare/同花顺等真实数据源
3. 风险提示：本工具仅提供技术分析参考，不构成任何投资建议，期货交易有风险，入市需谨慎
""")