from urllib.parse import urlparse, urlunparse

def replace_url_base(original_url: str, new_base: str) -> str:
    # Parse both URLs
    parsed_original = urlparse(original_url)
    parsed_new_base = urlparse(new_base)

    # Combine base path and original path
    combined_path = parsed_new_base.path.rstrip('/') + '/' + parsed_original.path.lstrip('/')

    # Construct new URL
    new_url = urlunparse((
        parsed_new_base.scheme,
        parsed_new_base.netloc,
        combined_path,
        parsed_original.params,
        parsed_original.query,
        parsed_original.fragment
    ))

    return new_url

if __name__ == "__main__":
    a= replace_url_base("http://localhost:9000/fds/fere", "https://localhaost:9000/minio")
    print(a)