#!/usr/bin/env python3
"""
Interactive Stardew Valley RAG Query Interface
"""

import sys
from stardew_rag import StardewRAG

def print_banner():
    """Print welcome banner."""
    print("\n" + "="*60)
    print("🌟 STARDEW VALLEY KNOWLEDGE BASE 🌟")
    print("="*60)
    print("Ask me anything about Stardew Valley!")
    print("Type 'quit' or 'exit' to leave")
    print("Type 'help' for example questions")
    print("="*60 + "\n")

def print_help():
    """Print example questions."""
    examples = [
        "How do I get iridium?",
        "What crops are best for profit in summer?",
        "How do I catch a legendary fish?",
        "What gifts does Abigail like?",
        "How do I upgrade my house?",
        "What are the community center bundles?",
        "How do I get a horse?",
        "What's the best way to make money in year 1?",
        "How do I get to Ginger Island?",
        "What are the best weapons in the game?"
    ]

    print("\n📝 Example questions you can ask:")
    print("-" * 40)
    for i, example in enumerate(examples, 1):
        print(f"{i:2d}. {example}")
    print("-" * 40 + "\n")

def format_response(response):
    """Format the response nicely."""
    print("\n🎯 Answer:")
    print("-" * 40)
    print(response['answer'])

    if response['source_documents']:
        print(f"\n📚 Sources ({len(response['source_documents'])}):")
        print("-" * 40)
        for i, source in enumerate(response['source_documents'], 1):
            title = source['title']
            url = source['url']
            print(f"{i}. {title}")
            if url:
                print(f"   🔗 {url}")
    print("\n")

def main():
    """Main interactive loop."""
    print_banner()

    # Initialize RAG system
    print("🔄 Initializing Stardew Valley knowledge base...")
    try:
        rag = StardewRAG()
        rag.initialize()
        print("✅ Ready to answer your questions!\n")
    except Exception as e:
        print(f"❌ Error initializing RAG system: {e}")
        sys.exit(1)

    # Interactive loop
    while True:
        try:
            query = input("🤔 Your question: ").strip()

            if not query:
                continue

            if query.lower() in ['quit', 'exit', 'q']:
                print("\n👋 Thanks for using the Stardew Valley knowledge base!")
                break

            if query.lower() in ['help', 'h']:
                print_help()
                continue

            print("\n🔍 Searching knowledge base...")
            response = rag.query(query)
            format_response(response)

        except KeyboardInterrupt:
            print("\n\n👋 Thanks for using the Stardew Valley knowledge base!")
            break
        except Exception as e:
            print(f"\n❌ Error processing query: {e}\n")

if __name__ == "__main__":
    main()