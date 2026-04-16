import os
import streamlit as st
from utils.checkpoint import load_checkpoint, save_checkpoint

CHECKPOINT_PATH = "checkpoints/demo.json"

os.makedirs("checkpoints", exist_ok=True)

st.title("检查点机制验证")

state = load_checkpoint(CHECKPOINT_PATH)

if state["status"] == "pending":
    user_input = st.text_input("请输入内容：")
    if st.button("确认"):
        if user_input:
            save_checkpoint(CHECKPOINT_PATH, {
                "status": "completed",
                "timestamp": None,
                "payload": {"content": user_input}
            })
            st.rerun()

else:
    st.success(f"已保存的内容：{state['payload'].get('content', '')}")
    if st.button("重置"):
        save_checkpoint(CHECKPOINT_PATH, {
            "status": "pending",
            "timestamp": None,
            "payload": {}
        })
        st.rerun()

st.divider()
st.subheader("当前检查点 JSON")
st.json(load_checkpoint(CHECKPOINT_PATH))
