import tiktoken


def count_tokens(messages):

    encoding = tiktoken.get_encoding("cl100k_base")

    total_tokens = 0

    for message in messages:

        content = str(message.content)

        total_tokens += len(
            encoding.encode(content)
        )

    return total_tokens