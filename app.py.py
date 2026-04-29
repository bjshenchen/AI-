import streamlit as st
import pandas as pd
import random
from datetime import datetime

# 设置页面配置
st.set_page_config(page_title="魔力星球-智能抽奖系统", layout="wide")

# --- 初始化核心逻辑 ---
if 'inventory' not in st.session_state:
    # 预设奖品配置
    st.session_state.inventory = [
        {"等级": "特等奖", "名称": "五一游大奖", "初始库存": 1, "剩余": 1, "概率": 1},
        {"等级": "一等奖", "名称": "智能音箱", "初始库存": 5, "剩余": 5, "概率": 10},
        {"等级": "二等奖", "名称": "品牌定制周边", "初始库存": 10, "剩余": 10, "概率": 30},
    ]
if 'history' not in st.session_state:
    st.session_state.history = []
if 'participants' not in st.session_state:
    # 模拟初始名单
    st.session_state.participants = pd.DataFrame({
        "姓名": ["用户A", "用户B", "用户C", "用户D", "用户E"],
        "手机号": ["138****0001", "138****0002", "138****0003", "138****0004", "138****0005"]
    })

# --- UI 界面 ---
st.title("🎡 魔力星球 · 数字化抽奖管理后台")
st.markdown("---")

# 侧边栏：规则配置（非技术人员可调）
with st.sidebar:
    st.header("⚙️ 奖项与概率配置")
    st.info("💡 提示：概率为触发门槛，若库存为0则会自动跳过该奖项。")
    
    total_prob = 0
    for i, item in enumerate(st.session_state.inventory):
        with st.expander(f"设置 - {item['等级']}"):
            item['名称'] = st.text_input("奖品名称", value=item['名称'], key=f"name_{i}")
            item['剩余'] = st.number_input("当前可用库存", value=item['剩余'], min_value=0, key=f"stock_{i}")
            item['概率'] = st.slider("中奖概率 (%)", 0.0, 100.0, float(item['概率']), key=f"prob_{i}")
            total_prob += item['概率']
    
    if total_prob > 100:
        st.warning(f"⚠️ 当前总概率为 {total_prob}%，已超过100%，系统将按权重降序判定。")

# 主界面：三个功能区
tab1, tab2, tab3 = st.tabs(["👥 名单管理", "🎯 抽奖现场", "📋 结果导出"])

with tab1:
    st.subheader("导入/管理候选人")
    # 支持手动编辑和数据模拟
    edited_df = st.data_editor(st.session_state.participants, num_rows="dynamic", use_container_width=True)
    st.session_state.participants = edited_df
    
    if st.button("✨ 随机生成50条假数据进行测试"):
        fake_data = pd.DataFrame({
            "姓名": [f"测试员{i}" for i in range(50)],
            "手机号": [f"150****{random.randint(1000, 9999)}" for _ in range(50)]
        })
        st.session_state.participants = pd.concat([st.session_state.participants, fake_data]).drop_duplicates()
        st.rerun()

with tab2:
    col_l, col_r = st.columns([2, 1])
    
    with col_l:
        st.subheader("开始抽奖")
        # 排除已中奖者（按姓名+手机号唯一识别）
        winners_list = [h['手机号'] for h in st.session_state.history]
        pool = st.session_state.participants[~st.session_state.participants['手机号'].isin(winners_list)]
        
        if st.button("🎲 抽取下一位", use_container_width=True, type="primary"):
            if pool.empty:
                st.error("❌ 错误：候选人名单已抽完或为空！")
            else:
                lucky_person = pool.sample(n=1).iloc[0]
                
                # 核心严密逻辑：库存校验
                roll = random.uniform(0, 100)
                win_item = None
                
                # 排序判定：优先判定概率且库存 > 0 的奖项
                sorted_prizes = sorted(st.session_state.inventory, key=lambda x: x['概率'], reverse=True)
                
                for prize in sorted_prizes:
                    if roll <= prize['概率']:
                        if prize['剩余'] > 0:
                            win_item = prize
                            break
                        else:
                            # 关键：如果命中了但没库存，这里可以做逻辑向下顺延或提示
                            st.toast(f"提示：命中{prize['等级']}但库存已发完", icon="⚠️")
                
                if win_item:
                    # 更新库存
                    prize['剩余'] -= 1
                    # 记录结果
                    res = {
                        "抽奖时间": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                        "姓名": lucky_person['姓名'],
                        "手机号": lucky_person['手机号'],
                        "所获等级": win_item['等级'],
                        "奖品内容": win_item['名称']
                    }
                    st.session_state.history.append(res)
                    st.balloons()
                    st.success(f"🎉 恭喜【{lucky_person['姓名']}】获得 {win_item['等级']}：{win_item['名称']}！")
                else:
                    st.info(f"很遗憾，【{lucky_person['姓名']}】未中奖（概率未命中）。")

    with col_r:
        st.subheader("实时库存监控")
        for item in st.session_state.inventory:
            color = "green" if item['剩余'] > 0 else "red"
            st.markdown(f"**{item['等级']}**: :{color}[{item['剩余']}] 件剩余")
            if item['剩余'] == 0:
                st.caption(f"🚫 {item['名称']} 已领完")

with tab3:
    st.subheader("中奖记录校验")
    if st.session_state.history:
        history_df = pd.DataFrame(st.session_state.history)
        st.dataframe(history_df, use_container_width=True)
        
        # 导出CSV，解决中文乱码
        csv = history_df.to_csv(index=False).encode('utf-8-sig')
        st.download_button(
            label="📥 点击下载中奖名单 (CSV)",
            data=csv,
            file_name=f"抽奖结果_{datetime.now().strftime('%m%d')}.csv",
            mime="text/csv",
        )
    else:
        st.write("暂无中奖产生。")