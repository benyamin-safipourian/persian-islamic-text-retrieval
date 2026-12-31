import gradio as gr
import requests

API_BASE_URL = "http://127.0.0.1:8000"

def check_backend_status():
    """Checks the health of the API and Reranker availability."""
    try:
        response = requests.get(f"{API_BASE_URL}/health", timeout=3)
        if response.status_code == 200:
            data = response.json()
            reranker_status = "🟢 Active (MMarco)" if data.get("reranker_available") else "🟡 Inactive (Dense-Only Fallback)"
            return f"🟢 API Connected | Reranker: {reranker_status}"
        return "🔴 API Error (Status Code mismatch)"
    except Exception:
        return "🔴 API Service is down. Please start the FastAPI backend."

def search_texts(query: str, top_k: int):
    # Sends a search request to the backend and maps the real response fields
    if not query.strip():
        # Hide all components if query is empty
        return [gr.update(visible=False) for _ in range(5)] + [gr.update(visible=False, value="") for _ in range(5)]
    
    payload = {
        "query": query,
        "top_k": top_k,
        "initial_k": max(20, top_k * 3)
    }
    
    try:
        # 120 seconds timeout to handle model warmups safely
        response = requests.post(f"{API_BASE_URL}/search", json=payload, timeout=120)
        
        if response.status_code != 200:
            return [gr.update(visible=True, label="Error")] + [gr.update(visible=False) for _ in range(4)] + \
                   [gr.update(visible=True, value=f"API returned status code: {response.status_code}")] + [gr.update(visible=False) for _ in range(4)]
        
        results = response.json().get("results", [])
        
        accordion_updates = []
        markdown_updates = []
        
        for i in range(5):
            if i < len(results):
                res = results[i]
                
                # Fetching fields directly based on your backend output
                snippet = res.get("snippet", "No content available")
                author_name = res.get("author_name", "Unknown Author")
                book_title = res.get("book_title", "Unknown Book")
                dense_score = res.get("dense_score")
                rerank_score = res.get("rerank_score")
                
                # Format Score output
                score_str = f"Rerank Score: {rerank_score:.4f}" if rerank_score is not None else f"Dense Score: {dense_score:.4f}"
                
                # Structure Card Title and internal markdown
                title = f"Result {i+1}: {author_name} - {book_title} ({score_str})"
                content = f"**Document UID:** `{res.get('text_uid')}`\n\n**Retrieved Text:**\n\n {snippet}"
                
                accordion_updates.append(gr.update(visible=True, label=title))
                markdown_updates.append(gr.update(visible=True, value=content))
            else:
                accordion_updates.append(gr.update(visible=False))
                markdown_updates.append(gr.update(visible=False, value=""))
                
        return accordion_updates + markdown_updates
        
    except Exception as e:
        # Display Connection Error in the first card
        return [gr.update(visible=True, label="Connection Error")] + [gr.update(visible=False) for _ in range(4)] + \
               [gr.update(visible=True, value=str(e))] + [gr.update(visible=False) for _ in range(4)]

# Define the UI (with RTL styling support)
with gr.Blocks(title="Persian-Islamic Text Retrieval", css=".gradio-container {direction: rtl;}") as demo:
    gr.Markdown("# 🔍 Persian/Islamic Text Retrieval System")
    
    status_box = gr.Textbox(
        value=check_backend_status(), 
        label="Service Status", 
        interactive=False
    )
    
    with gr.Row():
        with gr.Column(scale=4):
            query_input = gr.Textbox(
                label="Search Query", 
                placeholder="Enter your query here... ",
                lines=1
            )
        with gr.Column(scale=1):
            k_slider = gr.Slider(
                minimum=1, 
                maximum=5, 
                value=3, 
                step=1, 
                label="Number of Results (top_k)"
            )
            
    search_button = gr.Button("Search", variant="primary")
    
    gr.Markdown("### Results:")
    
    # Initialize 5 accordions and 5 markdown outputs inside them
    accordions = []
    markdown_components = []
    
    for idx in range(5):
        # Accordions are hidden by default
        acc = gr.Accordion(label=f"Result {idx+1}", open=True, visible=False)
        with acc:
            text_area = gr.Markdown()
            markdown_components.append(text_area)
        accordions.append(acc)
    
    # Since we need to update both Accordion properties (label/visibility) AND Markdown values:
    # Outputs list will consist of: [acc1, acc2, acc3, acc4, acc5, markdown1, markdown2, markdown3, markdown4, markdown5]
    all_outputs = accordions + markdown_components
    
    # Trigger events
    search_button.click(
        fn=search_texts, 
        inputs=[query_input, k_slider], 
        outputs=all_outputs
    )
    
    query_input.submit(
        fn=search_texts, 
        inputs=[query_input, k_slider], 
        outputs=all_outputs
    )

if __name__ == "__main__":
    demo.launch(server_name="127.0.0.1", server_port=7860)
