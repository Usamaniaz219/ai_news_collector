import html_to_markdown

def test_conversion():
    html = """
    <h1>Test Title</h1>
    <p>This is a <strong>bold</strong> and <em>italic</em> text.</p>
    <ul>
        <li>Item 1</li>
        <li>Item 2</li>
    </ul>
    <a href="https://example.com">Example Link</a>
    """
    
    print("Converting HTML to Markdown...")
    markdown = html_to_markdown.convert(html)
    print("\nConverted Markdown:")
    print("-" * 20)
    print(markdown)
    print("-" * 20)
    
    assert "# Test Title" in markdown
    assert "**bold**" in markdown
    assert "*italic*" in markdown
    assert "Item 1" in markdown
    assert "[Example Link](https://example.com)" in markdown
    
    print("\nAssertion passed! Conversion working correctly.")

if __name__ == "__main__":
    test_conversion()
