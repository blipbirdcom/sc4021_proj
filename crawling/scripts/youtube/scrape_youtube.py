
from googleapiclient.discovery import build
import pandas as pd
from tqdm import tqdm
import os
import json
import re

API_KEY = "xxx"
SEARCH_QUERY = "ai tools review"
MAX_VIDEOS = 200
MAX_COMMENTS_PER_VIDEO = 200

youtube = build("youtube", "v3", developerKey=API_KEY)

output_file = "youtube_comments.json"
skipped_file = "skipped_comments.json"


def extract_tools(text):
    text_lower = text.lower()
    found_tools = set()

    # ChatGPT / GPT variants
    if re.search(r"\b(chatgpt|gpt[-\s]?\d+(\.\d+)?o?)\b", text_lower):
        found_tools.add("chatgpt")

    # Gemini / Bard
    if re.search(r"\b(gemini|bard)\b", text_lower):
        found_tools.add("gemini")

    # Claude
    if re.search(r"\bclaude\b", text_lower):
        found_tools.add("claude")

    # Other AI tools 
    if len(found_tools) == 0:
        if re.search(r"\b(copilot|perplexity|midjourney|dall[-\s]?e|stable diffusion|grok)\b", text_lower):
            found_tools.add("others")

    return list(found_tools)



existing_comment_ids = set()
existing_data = []

if os.path.exists(output_file):
    with open(output_file, "r", encoding="utf-8") as f:
        existing_data = json.load(f)
        existing_comment_ids = {item["id"] for item in existing_data}


videos_data = []
comments_data = []
skipped_comments = []


def search_videos(query, max_results=200):
    video_ids = []
    next_page_token = None

    while len(video_ids) < max_results:

        request = youtube.search().list(
            part="snippet",
            q=query,
            type="video",
            maxResults=200,
            pageToken=next_page_token
        )

        response = request.execute()

        for item in response["items"]:
            video_ids.append(item["id"]["videoId"])

            if len(video_ids) >= max_results:
                break

        next_page_token = response.get("nextPageToken")

        if not next_page_token:
            break

    return video_ids


# get video details
def get_video_details(video_id):

    request = youtube.videos().list(
        part="snippet,statistics",
        id=video_id
    )

    response = request.execute()

    if len(response["items"]) == 0:
        return None

    item = response["items"][0]
    snippet = item["snippet"]

    return {
        "video_id": video_id,
        "title": snippet["title"],
        "channel": snippet["channelTitle"],
        "video_published": snippet["publishedAt"],
        "views": item["statistics"].get("viewCount", 0),
        "likes": item["statistics"].get("likeCount", 0)
    }


# get comments
def get_comments(video_id, max_comments=200):

    comments = []

    request = youtube.commentThreads().list(
        part="snippet",
        videoId=video_id,
        maxResults=200,
        textFormat="plainText"
    )

    while request and len(comments) < max_comments:

        response = request.execute()

        for item in response["items"]:

            top_comment = item["snippet"]["topLevelComment"]
            snippet = top_comment["snippet"]

            comment_id = top_comment["id"]

            # Skip duplicates
            if comment_id in existing_comment_ids:
                continue

            text = snippet["textDisplay"]
            tools = extract_tools(text)

            comment_obj = {
                "id": comment_id,
                "platform": "youtube",
                "tools": tools,
                "text": text,
                "created_at": snippet["publishedAt"],

                "engagement": {
                    "likes": snippet["likeCount"],
                    "replies": item["snippet"]["totalReplyCount"]
                },

                "sentiment": None
            }

            # no tool skip separately
            if len(tools) == 0:
                skipped_comments.append(comment_obj)
                continue

            # keep valid comments
            comments.append(comment_obj)

        request = youtube.commentThreads().list_next(request, response)

    return comments


# main
print("Searching videos")

video_ids = search_videos(SEARCH_QUERY, MAX_VIDEOS)

for vid in tqdm(video_ids):

    video_info = get_video_details(vid)

    if video_info:
        videos_data.append(video_info)

    comments = get_comments(vid, MAX_COMMENTS_PER_VIDEO)
    comments_data.extend(comments)


# save videos
videos_df = pd.DataFrame(videos_data)
videos_df.to_csv("youtube_videos.csv", index=False)


# save comments
existing_data.extend(comments_data)

with open(output_file, "w", encoding="utf-8") as f:
    json.dump(existing_data, f, indent=2, ensure_ascii=False)


# save skipped comments
with open(skipped_file, "w", encoding="utf-8") as f:
    json.dump(skipped_comments, f, indent=2, ensure_ascii=False)


print("Done scraping.")
print(f"Comments with tools: {len(comments_data)}")
print(f"Comments skipped (no tools): {len(skipped_comments)}")
print(f"Total stored comments: {len(existing_data)}")