"""A small, deliberately buggy module for testing codepilot on."""


def average(numbers):
    total = 0
    for n in numbers:
        total += n
    return total / len(numbers)  # bug: ZeroDivisionError on empty list


def get_user(users, user_id):
    for user in users:
        if user["id"] == user_id:
            return user
    # bug: implicitly returns None with no error, callers may not check


def cache_result(fn, cache={}):  # bug: mutable default argument shared across calls
    def wrapper(*args):
        if args in cache:
            return cache[args]
        result = fn(*args)
        cache[args] = result
        return result

    return wrapper


class Counter:
    count = 0  # bug: class-level attribute, shared across all instances

    def increment(self):
        self.count += 1
        return self.count


def parse_config(path):
    f = open(path)  # bug: file handle never closed
    lines = f.readlines()
    config = {}
    for line in lines:
        key, value = line.strip().split("=")  # bug: crashes on blank lines / lines without '='
        config[key] = value
    return config
