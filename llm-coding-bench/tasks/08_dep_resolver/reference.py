class MissingDependency(Exception):
    def __init__(self, package, required_by):
        super().__init__(package, required_by)
        self.package = package
        self.required_by = required_by


class CycleError(Exception):
    def __init__(self, cycle):
        super().__init__(cycle)
        self.cycle = cycle


def resolve(packages, targets):
    order = []
    done = set()
    for target in targets:
        if target in done:
            continue
        if target not in packages:
            raise MissingDependency(target, None)
        stack = [(target, iter(packages[target]))]
        on_path = {target: 0}
        while stack:
            name, it = stack[-1]
            dep = next(it, None)
            if dep is None:
                stack.pop()
                del on_path[name]
                done.add(name)
                order.append(name)
                continue
            if dep in done:
                continue
            if dep not in packages:
                raise MissingDependency(dep, name)
            if dep in on_path:
                path = [n for n, _ in stack[on_path[dep]:]]
                raise CycleError(path + [dep])
            on_path[dep] = len(stack)
            stack.append((dep, iter(packages[dep])))
    return order
