import streamlit as st
import requests
from dotenv import load_dotenv
import os

load_dotenv()
FASTAPI_URL = os.getenv("FASTAPI_URL")

st.set_page_config(page_title="音樂推薦系統", layout="wide")
st.title("音樂推薦系統")

tab1, tab2,tab3 = st.tabs(["探索所有歌曲","推薦與歌曲清單","音樂家排行榜"])

with tab1:
    st.subheader("探索所有歌曲")
    st.write("請輸入你想查詢的歌曲範圍")
    skip_input = st.number_input("從第幾首開始(skip):", min_value=0, value=0, step=1, help="輸入要跳過的歌曲數量，從0開始")
    limit_input = st.number_input("顯示多少首歌曲", min_value=1, value=10, step=1, help="輸入要顯示的歌曲數量")

    if st.button(f"取得歌曲(跳過{skip_input}首, 顯示{limit_input}首)"):
        try:
            songs_response = requests.get(
                f"{FASTAPI_URL}/songs",
                params={"skip": skip_input, "limit": limit_input}
            )
            if songs_response.status_code == 200:
                data = songs_response.json()
                if data:
                    st.write(f"以下是從第'{skip_input}'首開始，共'{limit_input}'首歌曲:")
                    cols = st.columns(5)
                    for idx, item in enumerate(data):
                        song = item.get("song", item)
                        artist_name = item["artist_name"]
                        col = cols[idx%5]

                        with col:
                            st.markdown(f"""<div style='border: 1px solid #ddd; padding: 16px; border-radius: 12px; margin-bottom: 12px; background-color: #f9f9f9; height: 220px; display: flex; flex-direction: column; justify-content: space-between; box-shadow: 2px 2px 5px rgba(0,0,0,0.1);'>
                            <h4 style='margin-bottom: 4px; font-size: 18px; color: #333;'>🎵 {song['song_title']}</h4>
                            <p style='margin: 0; font-size: 14px; color: #555;'><b>藝人：{artist_name}</b></p>
                            <p style='margin: 0; font-size: 12px; color: #777;'>歌曲 ID：`{song['song_id']}`</p>
                            </div>""", unsafe_allow_html=True)
                else:
                    st.info("系統中目前沒有歌曲資料，或輸入的範圍無結果")
            else:
                st.warning(f"取得歌曲失敗，HTTP 狀態碼: {songs_response.status_code}")
        except requests.exceptions.ConnectionError:
            st.error("無法連線到後端服務，請檢查 FastAPI 狀態。")
        except Exception as e:
            st.error(f"取得歌曲時發生錯誤：{e}")

with tab2:
    st.header("使用者推薦與歌曲瀏覽")
    user_ids = []

    try:
        user_list_resp = requests.get(f"{FASTAPI_URL}/users/")
        if user_list_resp.status_code == 200:
            user_ids = user_list_resp.json()[:10]
        else:
            st.warning(f"無法取得使用者列表，推薦功能可能受限，HTTP狀態碼:'{user_list_resp.status_code}'")
    except requests.exceptions.ConnectionError:
        st.error("無法連線到後端服務，請檢查網路或FastAPI狀態。")
    except Exception as e:
        st.error(f"取得使用者ID時發生錯誤:'{e}'")

    selected_user = st.selectbox("請選擇一位使用者來獲取推薦:", user_ids if user_ids else ["無可用使用者"])

    if st.button("取得推薦歌曲") and selected_user and selected_user !="無可用使用者":
        try:
            rec_response = requests.get(f"{FASTAPI_URL}/users/{selected_user}/recommendations")
            if rec_response.status_code == 200:
                data = rec_response.json()
                if data:
                    st.write(f"以下是為使用者**'{selected_user}'**推薦的歌曲:")
                    cols = st.columns(5)

                    for idx, item in enumerate(data):
                        song = item.get("song", item)
                        artist_name = item['artist_name']
                        col = cols[idx%5]

                        with col:
                            st.markdown(
                                f"""
                                <div style='border: 1px solid #ddd; padding: 16px; border-radius: 12px; margin-bottom: 12px; background-color: #f9f9f9; box-shadow: 2px 2px 5px rgba(0,0,0,0.1);'>
                                <h4 style='margin-bottom: 4px; font-size: 20px; color: #333;'>🎵 {song['song_title']}</h4>
                                <p style='margin: 0; font-size: 16px; color: #555;'><b>藝人：{artist_name}</b></p>
                                </div>
                                """,
                                unsafe_allow_html=True # 必須設定為 True 才能渲染 HTML
                                )
                else:
                    st.info(f"ℹ️ 目前沒有為使用者 `{selected_user}` 找到推薦歌曲。")
            else:
                st.warning(f"取得推薦失敗，HTTP 狀態碼：{rec_response.status_code}")
        except requests.exceptions.ConnectionError:
            st.error("無法連線到後端服務，請檢查 FastAPI 狀態。")
        except Exception as e:
            st.error(f"取得推薦時發生錯誤：{e}")

with tab3:
    if "selected_artist" not in st.session_state:
        st.subheader("🎤 音樂家排行榜")

        # 1. 建立表單，將選擇器與送出按鈕包在一起
        with st.form(key="artist_limit_form"):
            display_limit = st.selectbox(
                "請選擇要顯示的音樂家數量：",
                [4, 8, 12, 20, 50, 100],
                index=1
            )
            # 表單專用的送出按鈕
            submit_button = st.form_submit_button(label="確認顯示")

        # 2. 只有當按下送出按鈕時（或已經送出過），才執行查詢
        if submit_button or "confirmed_limit" in st.session_state:
            # 如果是剛按下送出，就把新的數量存進 session_state
            if submit_button:
                st.session_state.confirmed_limit = display_limit
            
            # 讀取目前確認要顯示的數量
            current_limit = st.session_state.confirmed_limit

            try:
                artist_response = requests.get(
                    f"{FASTAPI_URL}/artists/",
                    params={
                        "skip": 0,
                        "limit": 100
                    },
                    timeout=10
                )

                if artist_response.status_code == 200:
                    artists = artist_response.json()

                    if artists:
                        # 按照熱門度由高到低排序
                        artists = sorted(
                            artists,
                            key=lambda x: x.get("artist_hotness") or 0,
                            reverse=True
                        )

                        # 依照確認後的數量顯示
                        artists = artists[:current_limit]

                        st.write(f"目前顯示熱門度最高的 {len(artists)} 位音樂家")

                        # 每列顯示 4 位音樂家
                        cols = st.columns(4)

                        for idx, artist in enumerate(artists):
                            col = cols[idx % 4]

                            with col:
                                st.markdown(f"""<div style='border: 1px solid #ddd; padding: 16px; border-radius: 12px; margin-bottom: 12px; background-color: #f9f9f9; height: 220px; display: flex; flex-direction: column; justify-content: space-between; box-shadow: 2px 2px 5px rgba(0,0,0,0.1);'>
                                            <h4 style='margin-bottom: 4px; font-size: 18px; color: #333;'>🎤 {artist['artist_name']}</h4>
                                            <p style='margin: 0; font-size: 14px; color: #555;'><b>音樂家 ID：{artist['artist_id']}</b></p>
                                            <p style='margin: 0; font-size: 12px; color: #777;'> 🔥 熱門程度：{float(artist.get('artist_hotness') or 0):.4f}</p>
                                            <p style='margin: 0; font-size: 12px; color: #777;'>🏆 排名：第 {idx + 1} 名</p>
                                            </div>""", unsafe_allow_html=True)

                                if st.button(
                                    "查看作品",
                                    key=f"artist_{artist['artist_id']}"
                                ):
                                    st.session_state.selected_artist = artist
                                    st.rerun()
                    else:
                        st.info("目前沒有音樂家資料。")
                else:
                    st.warning(f"取得音樂家失敗：{artist_response.status_code}")

            except requests.exceptions.ConnectionError:
                st.error("無法連線到 FastAPI，請檢查後端服務。")
            except Exception as e:
                st.error(f"取得音樂家時發生錯誤：{e}")

    # =================================
    # 顯示選定音樂家的作品
    # =================================

    elif "selected_artist" in st.session_state:
        
        artist = st.session_state.selected_artist

        st.divider()

        st.header(f"🎵 {artist['artist_name']} 的作品")

        if st.button("⬅️ 返回音樂家排行榜"):
            del st.session_state.selected_artist
            if "confirmed_limit" in st.session_state:
                del st.session_state.confirmed_limit
            st.rerun()

        try:
            song_response = requests.get(
                f"{FASTAPI_URL}/artists/{artist['artist_id']}/songs",
                params={
                    "skip": 0,
                    "limit": 100
                },
                timeout=10
            )

            if song_response.status_code == 200:

                songs = song_response.json()

                if songs:

                    st.write(f"共找到 {len(songs)} 首歌曲")

                    cols = st.columns(4)

                    for idx, item in enumerate(songs):

                        col = cols[idx % 4]

                        song = item.get("song", item)

                        with col:
                            st.markdown(f"""<div style='border: 1px solid #ddd; padding: 16px; border-radius: 12px; margin-bottom: 12px; background-color: #f9f9f9; height: 150px; display: flex; flex-direction: column; justify-content: space-between; box-shadow: 2px 2px 5px rgba(0,0,0,0.1);'>
                                            <h4 style='margin-bottom: 4px; font-size: 18px; color: #333;'>🎵 {song['song_title']}</h4>
                                            <p style='margin: 0; font-size: 14px; color: #555;'><b>歌曲 ID：{song['song_id']}</b></p>
                                            </div>""", unsafe_allow_html=True)

                else:
                    st.info("這位音樂家目前沒有歌曲。")

            else:
                st.warning(
                    f"取得歌曲失敗：{song_response.status_code}"
                )

        except requests.exceptions.ConnectionError:
            st.error("無法連線到 FastAPI。")

        except Exception as e:
            st.error(f"取得歌曲時發生錯誤：{e}")
