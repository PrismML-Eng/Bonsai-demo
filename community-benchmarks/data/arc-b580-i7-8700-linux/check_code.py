"""Bounded functional checks for generated functions; no imports/attributes/IO."""
import ast
import json
import resource
import sys

def check(source,function):
    resource.setrlimit(resource.RLIMIT_CPU,(1,1))
    resource.setrlimit(resource.RLIMIT_AS,(128*1024**2,128*1024**2))
    if source.strip().startswith('```'):
        source='\n'.join(source.strip().splitlines()[1:-1])
    tree=ast.parse(source)
    assert len(source)<12000 and sum(1 for _ in ast.walk(tree))<1000
    allowed=(ast.Module,ast.FunctionDef,ast.arguments,ast.arg,ast.Return,ast.Assign,ast.AugAssign,ast.If,ast.While,ast.For,ast.Raise,ast.Break,ast.Continue,ast.Pass,ast.Expr,ast.Name,ast.Load,ast.Store,ast.Constant,ast.Call,ast.BinOp,ast.UnaryOp,ast.BoolOp,ast.Compare,ast.Subscript,ast.List,ast.Tuple,ast.IfExp,ast.Add,ast.Sub,ast.Mult,ast.Div,ast.FloorDiv,ast.Mod,ast.USub,ast.UAdd,ast.Not,ast.And,ast.Or,ast.Eq,ast.NotEq,ast.Lt,ast.LtE,ast.Gt,ast.GtE)
    assert len(tree.body)==1 and isinstance(tree.body[0],ast.FunctionDef)
    assert tree.body[0].name==function and not tree.body[0].decorator_list
    assert not tree.body[0].args.defaults
    # Type hints do not change these functional tests; never evaluate annotations.
    tree.body[0].returns=None
    for arg in ast.walk(tree.body[0].args):
        if isinstance(arg,ast.arg):arg.annotation=None
    for node in ast.walk(tree):
        assert isinstance(node,allowed),type(node).__name__
        if isinstance(node,ast.Name):assert not node.id.startswith('_')
        if isinstance(node,ast.Call):assert isinstance(node.func,ast.Name) and node.func.id in ('min','max','len','range','ValueError')
        if isinstance(node,ast.Constant) and isinstance(node.value,(int,float)):assert abs(node.value)<=10000
    env={'__builtins__':{'min':min,'max':max,'len':len,'range':range,'ValueError':ValueError}}
    exec(compile(tree,'generated','exec'),env)
    fn=env[function];passed=0
    if function=='clamp':
        for args,expected in [((-5,0,10),0),((5,0,10),5),((15,0,10),10),((0,0,0),0),((.5,0,1),.5)]:
            assert fn(*args)==expected;passed+=1
        try:fn(2,5,1)
        except ValueError:passed+=1
        else:raise AssertionError('Missing invalid-bounds error')
    else:
        for items,target,expected in [([],3,-1),([1],1,0),([1],0,-1),([-3,0,4,8],-3,0),([-3,0,4,8],8,3),([-3,0,4,8],4,2),([-3,0,4,8],5,-1)]:
            assert fn(items,target)==expected;passed+=1
    return passed

if __name__=='__main__':
    try:
        data=json.load(sys.stdin);print(json.dumps({'pass':True,'cases':check(data['source'],data['function'])}))
    except Exception as e:
        print(json.dumps({'pass':False,'error':str(e)}))
