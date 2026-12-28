#!/usr/bin/env python3
"""What the header tool of Unreal does, as far as the stand-ins need it. Reads every header below Source that includes its own X.generated.h, writes X.generated.h and X.gen.cpp,
and complains about what the real tool would refuse. Also looks whether every module whose headers are used stands in the Build.cs.

    python3 headers.py <folder Source> <folder for the results>            1 as exit code when something is wrong
    python3 headers.py --links <folder Source> <module> <text of nm -uC>   which modules a finished library really needs, against its Build.cs"""
import os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__)); FAKE = os.path.join(HERE, 'fake'); wrong = []


def bad(path, line, text): wrong.append('%s:%d: error: %s' % (path, line, text))


# ------------------------------------------------------------------ what may stand in the brackets of the macros
CLASS_WORDS = set('''Abstract AdvancedClassDisplay AutoCollapseCategories AutoExpandCategories Blueprintable BlueprintType ClassGroup CollapseCategories Config Const ConversionRoot CustomConstructor CustomFieldNotify DefaultConfig
DefaultToInstanced DependsOn Deprecated DontAutoCollapseCategories DontCollapseCategories EarlyAccessPreview EditInlineNew EditorConfig Experimental GlobalUserConfig HideCategories HideDropdown HideFunctions Intrinsic MinimalAPI NonTransient
NotBlueprintable NotBlueprintType NotEditInlineNew NotPlaceable Optional PerObjectConfig PerPlatformConfig Placeable ProjectUserConfig ShowCategories ShowFunctions SparseClassDataTypes Transient Within meta'''.lower().split())
PROPERTY_WORDS = set('''AdvancedDisplay AssetRegistrySearchable BlueprintAssignable BlueprintAuthorityOnly BlueprintCallable BlueprintGetter BlueprintReadOnly BlueprintReadWrite BlueprintSetter Category Config DuplicateTransient EditAnywhere
EditDefaultsOnly EditFixedSize EditInline EditInstanceOnly Export FieldNotify Getter GlobalConfig Instanced Interp Localized Native NoClear NonPIEDuplicateTransient NonTransactional NotReplicated Replicated ReplicatedUsing SaveGame Setter
SimpleDisplay SkipSerialization TextExportTransient Transient VisibleAnywhere VisibleDefaultsOnly VisibleInstanceOnly meta'''.lower().split())
FUNCTION_WORDS = set('''BlueprintAuthorityOnly BlueprintCallable BlueprintCosmetic BlueprintGetter BlueprintImplementableEvent BlueprintNativeEvent BlueprintPure BlueprintSetter CallInEditor Category Client CustomThunk Exec FieldNotify
NetMulticast Reliable SealedEvent Server Unreliable Variadic WithValidation meta'''.lower().split())
STRUCT_WORDS = set('Atomic BlueprintType HasDefaults HasNoOpConstructor Immutable IsAlwaysAccessible IsCoreType NoExport meta'.lower().split())
ENUM_WORDS = set('BlueprintType Flags meta'.lower().split())
# conditions under which reflected members may stand (everything else is skipped by the real tool or refused)
KNOWN_IF = ('WITH_EDITOR', 'WITH_EDITORONLY_DATA', '0', '1', '!CPP', 'CPP', 'WITH_VERSE_VM')
SIMPLE = set('''bool uint8 int8 int16 uint16 int32 uint32 int64 uint64 float double FString FName FText FVector FVector2D FVector4 FRotator FQuat FTransform FLinearColor FColor FMatrix FIntPoint FIntVector FBox FGuid FDateTime FTimespan FMargin
FSoftObjectPath FSoftClassPath FKey FHitResult FTimerHandle FSlateFontInfo FSlateBrush FSlateColor FPostProcessSettings FVector3f FVector2f FVector4f FQuat4f FRotator3f FInputActionValue FUniqueNetIdRepl'''.split())
NOT_IN_BLUEPRINT = {'int8', 'int16', 'uint16', 'uint32', 'uint64'}


def blank(text):
    """the same text without comments (spaces instead, so that places stay the same)"""
    out = []; i = 0; n = len(text)
    while i < n:
        two = text[i:i + 2]
        if two == '//':
            j = text.find('\n', i); j = n if j < 0 else j; out.append(' ' * (j - i)); i = j
        elif two == '/*':
            j = text.find('*/', i + 2); j = n if j < 0 else j + 2; out.append(re.sub(r'[^\n]', ' ', text[i:j])); i = j
        elif text[i] in '"\'' and not (text[i] == "'" and i and (text[i - 1].isalnum())):
            j = i + 1
            while j < n and text[j] != text[i]: j += 2 if text[j] == '\\' else 1
            out.append(text[i:j + 1]); i = j + 1
        else: out.append(text[i]); i += 1
    return ''.join(out)


def close(text, i):
    """place of the bracket that closes the one at i. Strings are jumped over"""
    pair = {'(': ')', '{': '}', '[': ']'}; want = [pair[text[i]]]; i += 1
    while want:
        if i >= len(text): return -1
        c = text[i]
        if c in '"\'' and not (c == "'" and text[i - 1].isalnum()):
            j = i + 1
            while j < len(text) and text[j] != c: j += 2 if text[j] == '\\' else 1
            i = j
        elif c in pair: want.append(pair[c])
        elif c == want[-1]: want.pop()
        i += 1
    return i - 1


def parts(s, sep=','):
    """cut at commas that stand outside of all brackets"""
    out = []; depth = 0; now = ''; i = 0
    while i < len(s):
        c = s[i]
        if c == '"':
            j = i + 1
            while j < len(s) and s[j] != '"': j += 2 if s[j] == '\\' else 1
            now += s[i:j + 1]; i = j + 1; continue
        if c in '([{<': depth += 1
        elif c in ')]}' or c == '>' and s[i - 1:i] != '-': depth -= 1
        if c == sep and depth == 0: out.append(now); now = ''
        else: now += c
        i += 1
    out.append(now); return [p.strip() for p in out if p.strip()]


def words(args): return {p.split('=')[0].strip().lower(): p.split('=', 1)[1].strip() if '=' in p else '' for p in parts(args)}


def engine():
    """classes and headers of the stand-ins: class -> (parent, module, header, takes an FObjectInitializer), header -> module"""
    kinds = {}; heads = {}
    for folder, _, names in os.walk(FAKE):
        for name in names:
            if not name.endswith('.h'): continue
            path = os.path.join(folder, name); text = open(path, encoding='utf-8').read(); rel = os.path.relpath(path, FAKE); m = re.match(r'// (\w+): ', text)
            if not m: continue
            heads[rel] = m.group(1)
            for c in re.finditer(r'\bFAKE_CLASS\((\w+), (\w+)\)', text): kinds[c.group(1)] = (c.group(2), m.group(1), rel, bool(re.search(r'\b%s\(const FObjectInitializer& ' % c.group(1), text)))
            for c in re.finditer(r'\b(?:class|struct|enum class)\s+(?:\w+_API\s+)?([AUFTEIS][A-Z]\w+)', text): kinds.setdefault(c.group(1), (None, m.group(1), rel, True))
    kinds.setdefault('UObject', (None, 'CoreUObject', 'UObject/Object.h', True)); return kinds, heads


THEIRS = set()          # structs with USTRUCT and dynamic delegates of all headers of the project: the reflection knows them everywhere


class Header:
    def __init__(self, path, module, source):
        self.path = path; self.module = module; self.rel = os.path.relpath(path, source); self.name = os.path.splitext(os.path.basename(path))[0]
        self.raw = open(path, encoding='utf-8').read(); self.text = blank(self.raw); self.types = []; self.own = {}; self.id = 'FID_' + re.sub(r'\W', '_', self.rel)

        THEIRS.update(re.findall(r'\bUSTRUCT\s*\([^)]*\)\s*struct\s+(?:\w+_API\s+)?(F\w+)', self.text)); THEIRS.update(re.findall(r'\bDECLARE_DYNAMIC_(?:MULTICAST_)?(?:SPARSE_)?DELEGATE(?:_\w+Params?)?\s*\(\s*(F\w+)', self.text)); THEIRS.update(re.findall(r'\bDECLARE_DYNAMIC_DELEGATE_RetVal\w*\s*\(\s*[^,]+,\s*(F\w+)', self.text))

    def line(self, at): return self.text.count('\n', 0, at) + 1

    def bad(self, at, text): bad(self.path, self.line(at), text)

    def conditions(self):
        """for every line the conditions of the preprocessor around it"""
        out = []; stack = []
        for l in self.text.split('\n'):
            m = re.match(r'\s*#\s*(if|ifdef|ifndef|elif|else|endif)\b(.*)', l)
            if m:
                k, c = m.group(1), m.group(2).strip()
                if k in ('if', 'ifdef', 'ifndef'): stack.append(c if k == 'if' else k + ' ' + c)
                elif k in ('elif', 'else') and stack: stack[-1] = c if k == 'elif' else '!(' + stack[-1] + ')'
                elif k == 'endif' and stack: stack.pop()
            out.append(tuple(stack))
        return out

    def read(self, kinds):
        t = self.text; inc = [(m.group(1), m.start()) for m in re.finditer(r'^\s*#\s*include\s*[<"]([^>"]+)[>"]', self.raw, re.M) if t[m.start():m.end()].strip()]; mine = self.name + '.generated.h'
        gen = [i for i in inc if i[0].endswith('.generated.h')]
        if not gen: return False
        if [g[0] for g in gen] != [mine]: self.bad(gen[0][1], 'the only generated header to include here is %s' % mine)
        if inc[-1][0] != mine: self.bad(gen[0][1], '%s has to be the last include of the header' % mine)
        if not re.search(r'^\s*#\s*pragma\s+once', t, re.M): self.bad(0, '#pragma once is missing')
        cond = self.conditions()
        for m in re.finditer(r'\b(UCLASS|USTRUCT|UENUM|UINTERFACE)\s*\(', t):
            a = m.end() - 1; b = close(t, a); kind = m.group(1); w = words(t[a + 1:b]); known = CLASS_WORDS if kind in ('UCLASS', 'UINTERFACE') else STRUCT_WORDS if kind == 'USTRUCT' else ENUM_WORDS
            for x in w:
                if x not in known: self.bad(m.start(), '%s: unknown word %s' % (kind, x))
            if any(c not in KNOWN_IF for c in cond[self.line(m.start()) - 1]): self.bad(m.start(), '%s inside #if %s' % (kind, cond[self.line(m.start()) - 1]))
            if kind == 'UENUM':
                e = re.match(r'\s*enum\s+(class\s+)?(\w+)\s*(?::\s*(\w+))?\s*\{', t[b + 1:])
                if not e: self.bad(m.start(), 'UENUM without an enum behind it'); continue
                if e.group(1) and 'blueprinttype' in w and e.group(3) != 'uint8': self.bad(m.start(), 'an enum for blueprints has to be a uint8')
                x = b + 1 + e.end() - 1; y = close(t, x); self.types.append(dict(kind='enum', name=e.group(2), scoped=bool(e.group(1)), at=m.start(), values=[re.match(r'\w+', v).group(0) for v in parts(re.sub(r'UMETA\s*\([^)]*\)', '', t[x + 1:y]))])); continue
            h = re.match(r'\s*(class|struct)\s+(?:alignas\([^)]*\)\s*)?(?:(\w+_API)\s+)?(\w+)\s*(final\s*)?(?::\s*([^{]*))?\{', t[b + 1:])
            if not h or (h.group(1) == 'class') != (kind == 'UCLASS' or kind == 'UINTERFACE'): self.bad(m.start(), '%s without a class or struct behind it' % kind); continue
            x = b + 1 + h.end() - 1; y = close(t, x); c = dict(kind='class' if kind == 'UCLASS' else 'struct', name=h.group(3), api=h.group(2), words=w, at=m.start(), line=self.line(m.start()), parents=[re.sub(r'^(public|protected|private|virtual)\s+', '', p) for p in parts(h.group(5) or '')], begin=x + 1, end=y)
            if c['api'] and c['api'] != self.module.upper() + '_API': self.bad(m.start(), '%s belongs to another module' % c['api'])
            self.members(c, cond); self.types.append(c); self.own[c['name']] = c
        return True

    def members(self, c, cond):
        t = self.text; i = c['begin']; access = 'private' if c['kind'] == 'class' else 'public'; c.update(properties=[], functions=[], body=None, constructor=None, destructor=False, own=set(), helper=False)
        while i < c['end']:
            m = re.compile(r'\s+|#[^\n]*(?:\\\n[^\n]*)*').match(t, i)
            if m: i = m.end(); continue
            m = re.compile(r'(public|protected|private)\s*:(?!:)').match(t, i)
            if m: access = m.group(1); i = m.end(); continue
            m = re.compile(r'(GENERATED_BODY|GENERATED_USTRUCT_BODY|GENERATED_UCLASS_BODY)\s*\(\s*\)').match(t, i)
            if m: c['body'] = self.line(i); c['legacy'] = m.group(1) == 'GENERATED_UCLASS_BODY'; access = 'private' if c['kind'] == 'class' else access; i = m.end(); continue
            m = re.compile(r'(UPROPERTY|UFUNCTION)\s*\(').match(t, i)
            if m:
                b = close(t, m.end() - 1); w = words(t[m.end():b]); start = i; j = b + 1; line = self.line(i)
                if m.group(1) == 'UFUNCTION': j = self.stop(j, True)
                else:
                    while t[j] not in ';{=': j += 1
                d = ' '.join(t[b + 1:j].split()); inside = cond[line - 1]
                if any(q not in KNOWN_IF for q in inside): self.bad(start, '%s inside #if %s' % (m.group(1), inside))
                if m.group(1) == 'UPROPERTY': self.property(c, start, w, d, access, inside); i = self.stop(j, False)
                else: self.function(c, start, w, d, access, inside); i = j + 1 if t[j] == ';' else close(t, j) + 1
                continue
            # anything else: one declaration
            j = self.stop(i, True); d = ' '.join(t[i:j].split())
            if re.match(r'(explicit\s+)?%s\s*\(' % c['name'], d):
                p = d[d.index('(') + 1:close(d, d.index('('))].strip(); c['helper'] |= 'FVTableHelper' in p
                if 'FVTableHelper' not in p: c['constructor'] = 'initializer' if re.match(r'(const\s+)?(class\s+)?FObjectInitializer\b', p) else 'plain' if not p or all('=' in q for q in parts(p)) else c['constructor']
            if re.match(r'(virtual\s+)?~%s\s*\(' % c['name'], d): c['destructor'] = True
            f = re.match(r'(?:virtual\s+|static\s+|inline\s+|FORCEINLINE\s+)*[\w:<>,&*\s]+?[\s&*](\w+)\s*\(', d)
            if f: c['own'].add(f.group(1))
            i = close(t, j) + 1 if j < c['end'] and t[j] == '{' else j + 1

    def stop(self, i, brace):
        """end of a declaration: the ; or the { of a body"""
        t = self.text
        while i < len(t):
            ch = t[i]
            if ch == ';' or brace and ch == '{': return i
            if ch == '=' and brace:                      # a value behind it may have { }
                while t[i] != ';': i = close(t, i) + 1 if t[i] in '({[' else i + 1
                return i
            i = close(t, i) + 1 if ch in '({[' else i + 1
        return i

    def property(self, c, at, w, d, access, inside):
        for x in w:
            if x not in PROPERTY_WORDS: self.bad(at, 'UPROPERTY: unknown word %s' % x)
        m = re.match(r'(.*?[\w>*&]\s*[\s*&>])(\w+)\s*(?::\s*(\d+))?(\[\w+\])?$', d)
        if not m: self.bad(at, 'UPROPERTY: cannot read the member "%s"' % d); return
        kind = re.sub(r'\b(class|struct|enum|mutable)\s+', '', m.group(1)).strip(); name = m.group(2); why = self.type_wrong(kind)
        if why: self.bad(at, 'UPROPERTY %s: %s' % (name, why))
        if m.group(3) and not re.match(r'uint(8|32)$|bool$', kind): self.bad(at, 'UPROPERTY %s: a single bit has to be a uint8' % name)
        if access == 'private' and ('blueprintreadonly' in w or 'blueprintreadwrite' in w) and 'allowprivateaccess' not in w.get('meta', '').lower(): self.bad(at, 'UPROPERTY %s: private and open for blueprints' % name)
        edit = [x for x in ('editanywhere', 'editdefaultsonly', 'editinstanceonly', 'visibleanywhere', 'visibledefaultsonly', 'visibleinstanceonly') if x in w]
        if len(edit) > 1: self.bad(at, 'UPROPERTY %s: %s at the same time' % (name, ' and '.join(edit)))
        if any(p['name'].lower() == name.lower() for p in c['properties']): self.bad(at, 'UPROPERTY %s exists already' % name)
        c['properties'].append(dict(name=name, type=kind, words=w, inside=inside, at=at))

    def type_wrong(self, k):
        k = k.strip().rstrip('&').strip(); k = re.sub(r'^const\s+', '', k)
        m = re.match(r'(TArray|TSet|TMap|TOptional)\s*<(.*)>$', k)
        if m:
            inner = parts(m.group(2))
            if any(re.match(r'(TArray|TSet|TMap)\s*<', p) for p in inner): return 'a container inside a container: %s' % k
            return next((w for w in (self.type_wrong(p) for p in inner) if w), None)
        if re.match(r'(TObjectPtr|TWeakObjectPtr|TSoftObjectPtr|TSubclassOf|TSoftClassPtr|TLazyObjectPtr|TScriptInterface)\s*<\s*(const\s+)?(class\s+)?[UAI]\w+\s*>$', k): return None
        if re.match(r'TEnumAsByte\s*<\s*[\w:]+\s*>$', k) or re.match(r'[UA][A-Z]\w+\s*(const\s*)?\*$', k): return None
        if k in SIMPLE or k in self.own or k in THEIRS or re.match(r'E[A-Z]\w+$', k): return None
        if re.match(r'F[A-Z]\w+$', k): return None if k in ENGINE[0] and ENGINE[0][k][0] is None and k not in NOT_STRUCTS else '%s is not a type that the reflection knows' % k
        return '%s is not a type that the reflection knows' % k

    def function(self, c, at, w, d, access, inside):
        for x in w:
            if x not in FUNCTION_WORDS: self.bad(at, 'UFUNCTION: unknown word %s' % x)
        m = re.match(r'((?:virtual |static |inline |FORCEINLINE )*)(.*?[\s*&>])(\w+)\s*\((.*)\)\s*(const)?\s*(override|final|PURE_VIRTUAL.*)?$', d)
        if not m: self.bad(at, 'UFUNCTION: cannot read "%s"' % d); return
        name = m.group(3); back = m.group(2).strip(); args = []
        for p in parts(m.group(4)):
            q = re.match(r'(?:UPARAM\s*\([^)]*\)\s*)?(.*?[\w>*&]\s*[\s*&])(\w+)\s*(=.*)?$', p)
            if not q: self.bad(at, 'UFUNCTION %s: the parameter "%s" has no name' % (name, p)); continue
            args.append((q.group(1).strip(), q.group(2)))
        f = dict(name=name, back=back, args=args, words=w, static='static' in m.group(1), const=bool(m.group(5)), inside=inside, at=at)
        for k, n in [(back, 'result')] + args if back != 'void' else args:
            why = self.type_wrong(k)
            if why: self.bad(at, 'UFUNCTION %s, %s: %s' % (name, n, why))
            if ('blueprintcallable' in w or 'blueprintpure' in w) and re.sub(r'const|&|\s', '', k) in NOT_IN_BLUEPRINT: self.bad(at, 'UFUNCTION %s, %s: %s is not known to blueprints and Python' % (name, n, k))
            if any(p['name'].lower() == n.lower() for p in c['properties']): self.bad(at, 'UFUNCTION %s: the parameter %s is called like a property of the class' % (name, n))
        far = [x for x in ('server', 'client', 'netmulticast') if x in w]
        if far:
            if len(far) > 1 or back != 'void' or f['static']: self.bad(at, 'UFUNCTION %s: a call to another computer is one of Server, Client, NetMulticast, returns nothing and is not static' % name)
            if ('reliable' in w) == ('unreliable' in w): self.bad(at, 'UFUNCTION %s: needs Reliable or Unreliable' % name)
            for k, n in args:
                if k.endswith('&') and not k.startswith('const'): self.bad(at, 'UFUNCTION %s: %s has to be const' % (name, n))
        elif 'reliable' in w or 'unreliable' in w: self.bad(at, 'UFUNCTION %s: Reliable without Server or Client' % name)
        if 'callineditor' in w and args: self.bad(at, 'UFUNCTION %s: a button in the editor has no parameters' % name)
        if any(g['name'] == name for g in c['functions']): self.bad(at, 'UFUNCTION %s exists twice' % name)
        c['functions'].append(f)


NOT_STRUCTS = {'FCriticalSection', 'FMeshDescription', 'FRunnable', 'FArchive', 'FOutputDevice', 'FProperty'}; ENGINE = ({}, {})


def parent_takes(name, classes):
    """has the parent class a constructor with an FObjectInitializer? The real tool goes the same way"""
    while name in classes:
        c = classes[name]
        if c['constructor']: return c['constructor'] == 'initializer'
        name = c['parents'][0] if c['parents'] else 'UObject'
    return ENGINE[0].get(name, (None, '', '', True))[3]


def chain(name, classes):
    out = []
    while name: out.append(name); name = classes[name]['parents'][0] if name in classes and classes[name]['parents'] else (ENGINE[0].get(name) or (None,))[0]
    return out


FLAG = {'server': 'FUNC_NetServer', 'client': 'FUNC_NetClient', 'netmulticast': 'FUNC_NetMulticast', 'reliable': 'FUNC_NetReliable', 'blueprintcallable': 'FUNC_BlueprintCallable', 'blueprintpure': 'FUNC_BlueprintPure', 'exec': 'FUNC_Exec'}


def guard(inside, text): return ''.join('#if %s\n' % c for c in inside) + text + '\n' + '#endif\n' * len(inside)


def write(h, folder, classes):
    top = '// made by headers.py out of %s, nothing to change here\n' % h.rel; g = [top + '#ifdef %s_%s_generated_h\n#error "%s.generated.h comes twice: #pragma once is missing in %s.h"\n#endif\n#define %s_%s_generated_h' % (h.module.upper(), h.name, h.name, h.name, h.module.upper(), h.name),
        '#include "UObject/ObjectMacros.h"\n#include "UObject/ScriptMacros.h"\n#undef CURRENT_FILE_ID\n#define CURRENT_FILE_ID ' + h.id]
    s = [top + '#include "%s"\n#include "FakeProps.h"' % h.rel]
    for c in h.types:
        n = c['name']
        if c['kind'] == 'enum': s.append('FAKE_ENUM(%s, %s)' % (n, ', '.join('FAKE_V(%s)' % v for v in c['values']))); continue
        if c['body'] is None: h.bad(c['at'], '%s has no GENERATED_BODY()' % n); continue
        base = c['parents'][0] if c['parents'] else None; visit = [p for p in c['properties'] if re.search(r'\b(TObjectPtr|TSubclassOf|TScriptInterface)\b|\*$', p['type']) or p['type'] in h.own or re.match(r'TArray\s*<\s*(\w+)', p['type']) and re.match(r'TArray\s*<\s*(\w+)', p['type']).group(1) in h.own]
        refer = ''.join(guard(p['inside'], '\tfake::Refer(r, %s);' % p['name']) for p in visit)
        if c['kind'] == 'struct':
            if not re.match(r'F[A-Z]', n): h.bad(c['at'], 'the name of a USTRUCT begins with F')
            g.append('#define %s_%d_GENERATED_BODY friend struct FFakeOf_%s; public: static class UScriptStruct* StaticStruct(); %s void FakeVisit(fake::FRefs& r);' % (h.id, c['body'], n, 'using Super = %s;' % base if base else ''))
            s.append('struct FFakeOf_%s { static std::vector<FProperty*> Properties() { std::vector<FProperty*> List;\n%s\treturn List; } };\nUScriptStruct* %s::StaticStruct() { static UScriptStruct* S = nullptr; if (!S) { S = fake::MakeStruct(TEXT("%s"), TEXT("%s"), %s, sizeof(%s), alignof(%s), [](void* p) { ::new (p) %s(); }, [](void* p) { ((%s*)p)->~%s(); }, [](void* a, const void* b) { *(%s*)a = *(const %s*)b; }); for (FProperty* p : FFakeOf_%s::Properties()) S->FakeAdd(p); } return S; }\nvoid %s::FakeVisit([[maybe_unused]] fake::FRefs& r)\n{\n%s%s}'
                     % (n, ''.join(guard(p['inside'], '\tList.push_back(FAKE_PROP(%s, %s));' % (n, p['name'])) for p in c['properties']), n, n[1:], h.module, base + '::StaticStruct()' if base else 'nullptr', n, n, n, n, n, n, n, n, n, '\tSuper::FakeVisit(r);\n' if base else '', refer)); continue
        up = chain(n, classes)
        if 'UObject' not in up: h.bad(c['at'], '%s: the parent class %s is not known (its header has to be included, and it has to be a UCLASS)' % (n, base))
        actor = 'AActor' in up
        if n[0] != ('A' if actor else 'U') or not n[1:2].isupper(): h.bad(c['at'], 'the name of %s has to begin with %s' % (n, 'A' if actor else 'U'))
        for x in c['parents'][1:]:
            if x in ENGINE[0] and 'UObject' in chain(x, classes): h.bad(c['at'], '%s has two parents that are objects' % n)
        w = c['words']; flags = [k for x, k in (('abstract', 'CLASS_Abstract'), ('transient', 'CLASS_Transient'), ('notplaceable', 'CLASS_NotPlaceable'), ('config', 'CLASS_Config'), ('defaultconfig', 'CLASS_DefaultConfig')) if x in w]; takes = parent_takes(base, classes) if not c['constructor'] else c['constructor'] == 'initializer'
        body = ['friend struct FFakeOf_%s; public: using Super = %s; using ThisClass = %s; static UClass* StaticClass(); void* operator new(const size_t, void* InMem) { return InMem; } void operator delete(void*, void*) {} void operator delete(void*) {}' % (n, base, n)]
        far = [f for f in c['functions'] if any(x in f['words'] for x in ('server', 'client', 'netmulticast'))]
        for f in far:                                    # the real tool declares the other half of the call when the class does not
            if f['name'] + '_Implementation' not in c['own']: body.append('virtual void %s_Implementation(%s);' % (f['name'], ', '.join('%s %s' % a for a in f['args'])))
            if 'withvalidation' in f['words'] and f['name'] + '_Validate' not in c['own']: body.append('virtual bool %s_Validate(%s);' % (f['name'], ', '.join('%s %s' % a for a in f['args'])))
        if not c['constructor']: body.append('%s(const FObjectInitializer& ObjectInitializer = FObjectInitializer::Get()) : Super(ObjectInitializer) {}' % n if takes else '%s() {}' % n)
        if not c['helper']: body.append('%s(FVTableHelper& Helper);' % n)
        if not c['destructor']: body.append('virtual ~%s();' % n)
        body.append('static void FakeMake(void* At, const FObjectInitializer& Initializer); protected: virtual void FakeVisit(fake::FRefs& r) override; private: %s(%s&&) = delete; %s(const %s&) = delete; %s& operator=(%s&&) = delete; %s& operator=(const %s&) = delete; friend struct fake::FAccess; private:' % ((n,) * 8))
        g.append('#define %s_%d_PROLOG' % (h.id, c['line'])); g.append('#define %s_%d_%s %s' % (h.id, c['body'], 'GENERATED_BODY_LEGACY' if c.get('legacy') else 'GENERATED_BODY', ' \\\n\t'.join(body)))
        s.append('struct FFakeOf_%s\n{\n\tstatic std::vector<FProperty*> Properties() { std::vector<FProperty*> List;\n%s\treturn List; }\n\tstatic std::vector<fake::FFunctionInfo> Functions() { std::vector<fake::FFunctionInfo> f;\n%s\treturn f; }\n};' % (n, ''.join(guard(p['inside'], '\tList.push_back(FAKE_PROP(%s, %s));' % (n, p['name'])) for p in c['properties']),
            ''.join(guard(f['inside'], '\tf.push_back({TEXT("%s"), (uint32)(FUNC_Native%s), %s});' % (f['name'], ''.join(' | ' + FLAG[x] for x in f['words'] if x in FLAG) + (' | FUNC_Net' if f in far else '') + (' | FUNC_Static' if f['static'] else ''), 'nullptr' if f['args'] or f['back'] != 'void' or f['static'] else '[](UObject* o, void*) { ((%s*)o)->%s(); }' % (n, f['name']))) for f in c['functions'])))
        s.append('UClass* %s::StaticClass() { static UClass* C = nullptr; if (!C) { C = (UClass*)1; C = fake::MakeClass({TEXT("%s"), TEXT("%s"), []() -> UClass* { return Super::StaticClass(); }, sizeof(%s), alignof(%s), (uint32)(CLASS_Native%s), &%s::FakeMake, nullptr}); for (FProperty* p : FFakeOf_%s::Properties()) C->FakeAdd(p); fake::AddFunctions(C, FFakeOf_%s::Functions()); } return C; }' % (n, n[1:], h.module, n, n, ''.join(' | ' + k for k in flags), n, n, n))
        s.append('void %s::FakeMake(void* At, [[maybe_unused]] const FObjectInitializer& Initializer) { ::new (At) %s%s; }\nstatic const fake::FLater FakeLater_%s([] { %s::StaticClass(); });' % (n, n, '(Initializer)' if takes else '', n, n))
        if not c['helper']: s.append('%s::%s(FVTableHelper& Helper) : Super(Helper) {}' % (n, n))
        if not c['destructor']: s.append('%s::~%s() {}' % (n, n))
        s.append('void %s::FakeVisit(fake::FRefs& r)\n{\n\tSuper::FakeVisit(r);\n%s}' % (n, refer))
        for p in c['properties']: s.append(guard(p['inside'], 'static_assert([]<typename X>() { return !requires { &X::%s; }; }.template operator()<%s>(), "%s: %s is already a member of a parent class");' % (p['name'], base, n, p['name'])).rstrip('\n'))
        for f in far:
            k = [x for x in ('server', 'client', 'netmulticast') if x in f['words']][0]; names = [a[1] for a in f['args']]; size = ' + '.join('fake::SizeOf(%s)' % a for a in names) or '0'; sig = ', '.join('%s %s' % a for a in f['args'])
            s.append('void %s::%s(%s) { fake::Rpc(this, TEXT("%s"), (uint32)(FUNC_Net | %s%s), [%s](UObject* o) { ((%s*)o)->%s_Implementation(%s); }, %s); }' % (n, f['name'], sig, f['name'], FLAG[k], ' | FUNC_NetReliable' if 'reliable' in f['words'] else '', ', '.join(names), n, f['name'], ', '.join(names), size))
    for name, text in ((h.name + '.generated.h', '\n'.join(g) + '\n'), (h.name + '.gen.cpp', '\n'.join(s) + '\n')):
        p = os.path.join(folder, h.module, name); os.makedirs(os.path.dirname(p), exist_ok=True)
        if not os.path.exists(p) or open(p, encoding='utf-8').read() != text: open(p, 'w', encoding='utf-8').write(text)


def depends(source, module):
    t = blank(open(os.path.join(source, module, module + '.Build.cs'), encoding='utf-8').read()); out = set()
    for m in re.finditer(r'(?:Public|Private)DependencyModuleNames\s*\.\s*Add(?:Range)?\s*\(', t): out |= set(re.findall(r'"(\w+)"', t[m.end():close(t, m.end() - 1)]))
    return out


def modules(source): return sorted(d for d in os.listdir(source) if os.path.exists(os.path.join(source, d, d + '.Build.cs')))


def files(source, module): return sorted(os.path.join(f, n) for f, _, names in os.walk(os.path.join(source, module)) for n in names if n.endswith(('.h', '.cpp')))


def links(source, module, text):
    """names that a library takes from outside -> modules of the engine that have to stand in its Build.cs"""
    have = depends(source, module); kinds = ENGINE[0]; need = {}
    for l in text.split('\n'):
        m = re.match(r'\s*[UwW]\s+(?:(?:vtable|typeinfo|VTT|guard variable) for |non-virtual thunk to |virtual thunk to )?(?:.*?\s)?((?:\w+::)*)(~?\w+)(?:\[|\(|$)', re.sub(r'<[^<>]*>', '', re.sub(r'<[^<>]*>', '', l)))
        if not m: continue
        for k in m.group(1).split('::') + ([m.group(2)] if 'vtable' in l else []):
            if k in kinds and kinds[k][1] not in need: need[kinds[k][1]] = l.split(None, 1)[-1]
    for k in sorted(need):
        if k not in have: wrong.append('%s.Build.cs: error: the module %s is missing, the linker would not find %s' % (module, k, need[k][:120]))
    print('%s needs %s; not needed by the linker: %s' % (module, ', '.join(sorted(need)), ', '.join(sorted(have - set(need) - set(modules(source)))) or 'nothing'))


def main():
    global ENGINE
    ENGINE = engine()
    if sys.argv[1] == '--links': links(sys.argv[2], sys.argv[3], sys.stdin.read())
    else:
        source, folder = sys.argv[1:3]; heads = []; classes = {}
        for m in modules(source):
            have = depends(source, m) | {m}
            for f in files(source, m):
                for i, l in enumerate(blank(open(f, encoding='utf-8').read()).split('\n')):
                    q = re.match(r'\s*#\s*include\s*"([^"]+)"', l)
                    if q and q.group(1) in ENGINE[1] and ENGINE[1][q.group(1)] not in have and ENGINE[1][q.group(1)] not in ('TraceLog', 'Launch'): bad(f, i + 1, '%s belongs to the module %s, which is not in %s.Build.cs' % (q.group(1), ENGINE[1][q.group(1)], m))
                if f.endswith('.h'):
                    h = Header(f, m, source)
                    if h.read(ENGINE[0]): heads.append(h); classes.update({c['name']: c for c in h.types if c['kind'] == 'class'})
                    elif re.search(r'\b(UCLASS|USTRUCT|UENUM|GENERATED_BODY)\s*\(', h.text): bad(f, 1, '%s.generated.h is not included' % h.name)
                elif re.search(r'^\s*(UCLASS|USTRUCT|UENUM|UPROPERTY|UFUNCTION|GENERATED_BODY)\s*\(', blank(open(f, encoding='utf-8').read()), re.M): bad(f, 1, 'macros of the reflection work only in headers')
        short = {}
        for n in classes:
            if n[1:] in short or 'U' + n[1:] in ENGINE[0] or 'A' + n[1:] in ENGINE[0]: wrong.append('error: the name %s exists already' % n)
            short[n[1:]] = n
        for h in heads: write(h, folder, classes)
        print('%d headers, %d classes: %s' % (len(heads), len(classes), ', '.join(sorted(classes))))
    for w in wrong: print(w)
    return 1 if wrong else 0


if __name__ == '__main__': sys.exit(main())
