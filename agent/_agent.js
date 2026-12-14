📦
322572 /agent.js
251235 /agent.js.map
✄
// bridge.js
var bridge = function() {
  const { pageSize: e, pointerSize: t } = Process;
  class n {
    constructor(t2) {
      this.sliceSize = t2, this.slicesPerPage = e / t2, this.pages = [], this.free = [];
    }
    allocateSlice(t2, n2) {
      const r2 = void 0 === t2.near, o2 = 1 === n2;
      if (r2 && o2) {
        const e2 = this.free.pop();
        if (void 0 !== e2) return e2;
      } else if (n2 < e) {
        const { free: e2 } = this, i2 = e2.length, a2 = o2 ? null : ptr(n2 - 1);
        for (let n3 = 0; n3 !== i2; n3++) {
          const i3 = e2[n3], s2 = r2 || this._isSliceNear(i3, t2), l2 = o2 || i3.and(a2).isNull();
          if (s2 && l2) return e2.splice(n3, 1)[0];
        }
      }
      return this._allocatePage(t2);
    }
    _allocatePage(t2) {
      const n2 = Memory.alloc(e, t2), { sliceSize: r2, slicesPerPage: o2 } = this;
      for (let e2 = 1; e2 !== o2; e2++) {
        const t3 = n2.add(e2 * r2);
        this.free.push(t3);
      }
      return this.pages.push(n2), n2;
    }
    _isSliceNear(e2, t2) {
      const n2 = e2.add(this.sliceSize), { near: o2, maxDistance: i2 } = t2, a2 = r(o2.sub(e2)), s2 = r(o2.sub(n2));
      return a2.compare(i2) <= 0 && s2.compare(i2) <= 0;
    }
    freeSlice(e2) {
      this.free.push(e2);
    }
  }
  function r(e2) {
    const n2 = 4 === t ? 31 : 63, r2 = ptr(1).shl(n2).not();
    return e2.and(r2);
  }
  function o(e2, t2) {
    if (0 !== t2) throw new Error(e2 + " failed: " + t2);
  }
  const i = 805371904, a = 805372416, s = 1, { pointerSize: l } = Process, c = { exceptions: "propagate" };
  function d(e2, t2) {
    this.handle = e2, this.vm = t2, this.vtable = e2.readPointer();
  }
  function u(e2, t2, n2, r2) {
    let o2 = null;
    return function() {
      null === o2 && (o2 = new NativeFunction(this.vtable.add((e2 - 1) * l).readPointer(), t2, n2, c));
      let i2 = [o2];
      return i2 = i2.concat.apply(i2, arguments), r2.apply(this, i2);
    };
  }
  function h(e2, t2, { limit: n2 }) {
    let r2 = e2, o2 = null;
    for (let e3 = 0; e3 !== n2; e3++) {
      const e4 = Instruction.parse(r2), n3 = t2(e4, o2);
      if (null !== n3) return n3;
      r2 = e4.next, o2 = e4;
    }
    return null;
  }
  function p(e2) {
    let t2 = null, n2 = false;
    return function(...r2) {
      return n2 || (t2 = e2(...r2), n2 = true), t2;
    };
  }
  function f(e2, t2) {
    this.handle = e2, this.vm = t2;
  }
  d.prototype.deallocate = u(47, "int32", ["pointer", "pointer"], function(e2, t2) {
    return e2(this.handle, t2);
  }), d.prototype.getLoadedClasses = u(78, "int32", ["pointer", "pointer", "pointer"], function(e2, t2, n2) {
    o("EnvJvmti::getLoadedClasses", e2(this.handle, t2, n2));
  }), d.prototype.iterateOverInstancesOfClass = u(112, "int32", ["pointer", "pointer", "int", "pointer", "pointer"], function(e2, t2, n2, r2, i2) {
    o("EnvJvmti::iterateOverInstancesOfClass", e2(this.handle, t2, n2, r2, i2));
  }), d.prototype.getObjectsWithTags = u(114, "int32", ["pointer", "int", "pointer", "pointer", "pointer", "pointer"], function(e2, t2, n2, r2, i2, a2) {
    o("EnvJvmti::getObjectsWithTags", e2(this.handle, t2, n2, r2, i2, a2));
  }), d.prototype.addCapabilities = u(142, "int32", ["pointer", "pointer"], function(e2, t2) {
    return e2(this.handle, t2);
  });
  const _ = Process.pointerSize, m = { pointer: 34, uint8: 37, int8: 40, uint16: 43, int16: 46, int32: 49, int64: 52, float: 55, double: 58, void: 61 }, g = { pointer: 64, uint8: 67, int8: 70, uint16: 73, int16: 76, int32: 79, int64: 82, float: 85, double: 88, void: 91 }, b = { pointer: 114, uint8: 117, int8: 120, uint16: 123, int16: 126, int32: 129, int64: 132, float: 135, double: 138, void: 141 }, y = { pointer: 95, uint8: 96, int8: 97, uint16: 98, int16: 99, int32: 100, int64: 101, float: 102, double: 103 }, v = { pointer: 104, uint8: 105, int8: 106, uint16: 107, int16: 108, int32: 109, int64: 110, float: 111, double: 112 }, w = { pointer: 145, uint8: 146, int8: 147, uint16: 148, int16: 149, int32: 150, int64: 151, float: 152, double: 153 }, E = { pointer: 154, uint8: 155, int8: 156, uint16: 157, int16: 158, int32: 159, int64: 160, float: 161, double: 162 }, S = { exceptions: "propagate" };
  let N = null, L = [];
  function k(e2) {
    return L.push(e2), e2;
  }
  function C(e2) {
    return null === N && (N = e2.handle.readPointer()), N;
  }
  function j(e2, t2, n2, r2) {
    let o2 = null;
    return function() {
      null === o2 && (o2 = new NativeFunction(C(this).add(e2 * _).readPointer(), t2, n2, S));
      let i2 = [o2];
      return i2 = i2.concat.apply(i2, arguments), r2.apply(this, i2);
    };
  }
  f.dispose = function(e2) {
    L.forEach(e2.deleteGlobalRef, e2), L = [];
  }, f.prototype.getVersion = j(4, "int32", ["pointer"], function(e2) {
    return e2(this.handle);
  }), f.prototype.findClass = j(6, "pointer", ["pointer", "pointer"], function(e2, t2) {
    const n2 = e2(this.handle, Memory.allocUtf8String(t2));
    return this.throwIfExceptionPending(), n2;
  }), f.prototype.throwIfExceptionPending = function() {
    const e2 = this.exceptionOccurred();
    if (e2.isNull()) return;
    this.exceptionClear();
    const t2 = this.newGlobalRef(e2);
    this.deleteLocalRef(e2);
    const n2 = this.vaMethod("pointer", [])(this.handle, t2, this.javaLangObject().toString), r2 = this.stringFromJni(n2);
    this.deleteLocalRef(n2);
    const o2 = new Error(r2);
    throw o2.$h = t2, Script.bindWeak(o2, /* @__PURE__ */ function(e3, t3) {
      return function() {
        e3.perform((e4) => {
          e4.deleteGlobalRef(t3);
        });
      };
    }(this.vm, t2)), o2;
  }, f.prototype.fromReflectedMethod = j(7, "pointer", ["pointer", "pointer"], function(e2, t2) {
    return e2(this.handle, t2);
  }), f.prototype.fromReflectedField = j(8, "pointer", ["pointer", "pointer"], function(e2, t2) {
    return e2(this.handle, t2);
  }), f.prototype.toReflectedMethod = j(9, "pointer", ["pointer", "pointer", "pointer", "uint8"], function(e2, t2, n2, r2) {
    return e2(this.handle, t2, n2, r2);
  }), f.prototype.getSuperclass = j(10, "pointer", ["pointer", "pointer"], function(e2, t2) {
    return e2(this.handle, t2);
  }), f.prototype.isAssignableFrom = j(11, "uint8", ["pointer", "pointer", "pointer"], function(e2, t2, n2) {
    return !!e2(this.handle, t2, n2);
  }), f.prototype.toReflectedField = j(12, "pointer", ["pointer", "pointer", "pointer", "uint8"], function(e2, t2, n2, r2) {
    return e2(this.handle, t2, n2, r2);
  }), f.prototype.throw = j(13, "int32", ["pointer", "pointer"], function(e2, t2) {
    return e2(this.handle, t2);
  }), f.prototype.exceptionOccurred = j(15, "pointer", ["pointer"], function(e2) {
    return e2(this.handle);
  }), f.prototype.exceptionDescribe = j(16, "void", ["pointer"], function(e2) {
    e2(this.handle);
  }), f.prototype.exceptionClear = j(17, "void", ["pointer"], function(e2) {
    e2(this.handle);
  }), f.prototype.pushLocalFrame = j(19, "int32", ["pointer", "int32"], function(e2, t2) {
    return e2(this.handle, t2);
  }), f.prototype.popLocalFrame = j(20, "pointer", ["pointer", "pointer"], function(e2, t2) {
    return e2(this.handle, t2);
  }), f.prototype.newGlobalRef = j(21, "pointer", ["pointer", "pointer"], function(e2, t2) {
    return e2(this.handle, t2);
  }), f.prototype.deleteGlobalRef = j(22, "void", ["pointer", "pointer"], function(e2, t2) {
    e2(this.handle, t2);
  }), f.prototype.deleteLocalRef = j(23, "void", ["pointer", "pointer"], function(e2, t2) {
    e2(this.handle, t2);
  }), f.prototype.isSameObject = j(24, "uint8", ["pointer", "pointer", "pointer"], function(e2, t2, n2) {
    return !!e2(this.handle, t2, n2);
  }), f.prototype.newLocalRef = j(25, "pointer", ["pointer", "pointer"], function(e2, t2) {
    return e2(this.handle, t2);
  }), f.prototype.allocObject = j(27, "pointer", ["pointer", "pointer"], function(e2, t2) {
    return e2(this.handle, t2);
  }), f.prototype.getObjectClass = j(31, "pointer", ["pointer", "pointer"], function(e2, t2) {
    return e2(this.handle, t2);
  }), f.prototype.isInstanceOf = j(32, "uint8", ["pointer", "pointer", "pointer"], function(e2, t2, n2) {
    return !!e2(this.handle, t2, n2);
  }), f.prototype.getMethodId = j(33, "pointer", ["pointer", "pointer", "pointer", "pointer"], function(e2, t2, n2, r2) {
    return e2(this.handle, t2, Memory.allocUtf8String(n2), Memory.allocUtf8String(r2));
  }), f.prototype.getFieldId = j(94, "pointer", ["pointer", "pointer", "pointer", "pointer"], function(e2, t2, n2, r2) {
    return e2(this.handle, t2, Memory.allocUtf8String(n2), Memory.allocUtf8String(r2));
  }), f.prototype.getIntField = j(100, "int32", ["pointer", "pointer", "pointer"], function(e2, t2, n2) {
    return e2(this.handle, t2, n2);
  }), f.prototype.getStaticMethodId = j(113, "pointer", ["pointer", "pointer", "pointer", "pointer"], function(e2, t2, n2, r2) {
    return e2(this.handle, t2, Memory.allocUtf8String(n2), Memory.allocUtf8String(r2));
  }), f.prototype.getStaticFieldId = j(144, "pointer", ["pointer", "pointer", "pointer", "pointer"], function(e2, t2, n2, r2) {
    return e2(this.handle, t2, Memory.allocUtf8String(n2), Memory.allocUtf8String(r2));
  }), f.prototype.getStaticIntField = j(150, "int32", ["pointer", "pointer", "pointer"], function(e2, t2, n2) {
    return e2(this.handle, t2, n2);
  }), f.prototype.getStringLength = j(164, "int32", ["pointer", "pointer"], function(e2, t2) {
    return e2(this.handle, t2);
  }), f.prototype.getStringChars = j(165, "pointer", ["pointer", "pointer", "pointer"], function(e2, t2) {
    return e2(this.handle, t2, NULL);
  }), f.prototype.releaseStringChars = j(166, "void", ["pointer", "pointer", "pointer"], function(e2, t2, n2) {
    e2(this.handle, t2, n2);
  }), f.prototype.newStringUtf = j(167, "pointer", ["pointer", "pointer"], function(e2, t2) {
    const n2 = Memory.allocUtf8String(t2);
    return e2(this.handle, n2);
  }), f.prototype.getStringUtfChars = j(169, "pointer", ["pointer", "pointer", "pointer"], function(e2, t2) {
    return e2(this.handle, t2, NULL);
  }), f.prototype.releaseStringUtfChars = j(170, "void", ["pointer", "pointer", "pointer"], function(e2, t2, n2) {
    e2(this.handle, t2, n2);
  }), f.prototype.getArrayLength = j(171, "int32", ["pointer", "pointer"], function(e2, t2) {
    return e2(this.handle, t2);
  }), f.prototype.newObjectArray = j(172, "pointer", ["pointer", "int32", "pointer", "pointer"], function(e2, t2, n2, r2) {
    return e2(this.handle, t2, n2, r2);
  }), f.prototype.getObjectArrayElement = j(173, "pointer", ["pointer", "pointer", "int32"], function(e2, t2, n2) {
    return e2(this.handle, t2, n2);
  }), f.prototype.setObjectArrayElement = j(174, "void", ["pointer", "pointer", "int32", "pointer"], function(e2, t2, n2, r2) {
    e2(this.handle, t2, n2, r2);
  }), f.prototype.newBooleanArray = j(175, "pointer", ["pointer", "int32"], function(e2, t2) {
    return e2(this.handle, t2);
  }), f.prototype.newByteArray = j(176, "pointer", ["pointer", "int32"], function(e2, t2) {
    return e2(this.handle, t2);
  }), f.prototype.newCharArray = j(177, "pointer", ["pointer", "int32"], function(e2, t2) {
    return e2(this.handle, t2);
  }), f.prototype.newShortArray = j(178, "pointer", ["pointer", "int32"], function(e2, t2) {
    return e2(this.handle, t2);
  }), f.prototype.newIntArray = j(179, "pointer", ["pointer", "int32"], function(e2, t2) {
    return e2(this.handle, t2);
  }), f.prototype.newLongArray = j(180, "pointer", ["pointer", "int32"], function(e2, t2) {
    return e2(this.handle, t2);
  }), f.prototype.newFloatArray = j(181, "pointer", ["pointer", "int32"], function(e2, t2) {
    return e2(this.handle, t2);
  }), f.prototype.newDoubleArray = j(182, "pointer", ["pointer", "int32"], function(e2, t2) {
    return e2(this.handle, t2);
  }), f.prototype.getBooleanArrayElements = j(183, "pointer", ["pointer", "pointer", "pointer"], function(e2, t2) {
    return e2(this.handle, t2, NULL);
  }), f.prototype.getByteArrayElements = j(184, "pointer", ["pointer", "pointer", "pointer"], function(e2, t2) {
    return e2(this.handle, t2, NULL);
  }), f.prototype.getCharArrayElements = j(185, "pointer", ["pointer", "pointer", "pointer"], function(e2, t2) {
    return e2(this.handle, t2, NULL);
  }), f.prototype.getShortArrayElements = j(186, "pointer", ["pointer", "pointer", "pointer"], function(e2, t2) {
    return e2(this.handle, t2, NULL);
  }), f.prototype.getIntArrayElements = j(187, "pointer", ["pointer", "pointer", "pointer"], function(e2, t2) {
    return e2(this.handle, t2, NULL);
  }), f.prototype.getLongArrayElements = j(188, "pointer", ["pointer", "pointer", "pointer"], function(e2, t2) {
    return e2(this.handle, t2, NULL);
  }), f.prototype.getFloatArrayElements = j(189, "pointer", ["pointer", "pointer", "pointer"], function(e2, t2) {
    return e2(this.handle, t2, NULL);
  }), f.prototype.getDoubleArrayElements = j(190, "pointer", ["pointer", "pointer", "pointer"], function(e2, t2) {
    return e2(this.handle, t2, NULL);
  }), f.prototype.releaseBooleanArrayElements = j(191, "pointer", ["pointer", "pointer", "pointer", "int32"], function(e2, t2, n2) {
    e2(this.handle, t2, n2, 2);
  }), f.prototype.releaseByteArrayElements = j(192, "pointer", ["pointer", "pointer", "pointer", "int32"], function(e2, t2, n2) {
    e2(this.handle, t2, n2, 2);
  }), f.prototype.releaseCharArrayElements = j(193, "pointer", ["pointer", "pointer", "pointer", "int32"], function(e2, t2, n2) {
    e2(this.handle, t2, n2, 2);
  }), f.prototype.releaseShortArrayElements = j(194, "pointer", ["pointer", "pointer", "pointer", "int32"], function(e2, t2, n2) {
    e2(this.handle, t2, n2, 2);
  }), f.prototype.releaseIntArrayElements = j(195, "pointer", ["pointer", "pointer", "pointer", "int32"], function(e2, t2, n2) {
    e2(this.handle, t2, n2, 2);
  }), f.prototype.releaseLongArrayElements = j(196, "pointer", ["pointer", "pointer", "pointer", "int32"], function(e2, t2, n2) {
    e2(this.handle, t2, n2, 2);
  }), f.prototype.releaseFloatArrayElements = j(197, "pointer", ["pointer", "pointer", "pointer", "int32"], function(e2, t2, n2) {
    e2(this.handle, t2, n2, 2);
  }), f.prototype.releaseDoubleArrayElements = j(198, "pointer", ["pointer", "pointer", "pointer", "int32"], function(e2, t2, n2) {
    e2(this.handle, t2, n2, 2);
  }), f.prototype.getByteArrayRegion = j(200, "void", ["pointer", "pointer", "int", "int", "pointer"], function(e2, t2, n2, r2, o2) {
    e2(this.handle, t2, n2, r2, o2);
  }), f.prototype.setBooleanArrayRegion = j(207, "void", ["pointer", "pointer", "int32", "int32", "pointer"], function(e2, t2, n2, r2, o2) {
    e2(this.handle, t2, n2, r2, o2);
  }), f.prototype.setByteArrayRegion = j(208, "void", ["pointer", "pointer", "int32", "int32", "pointer"], function(e2, t2, n2, r2, o2) {
    e2(this.handle, t2, n2, r2, o2);
  }), f.prototype.setCharArrayRegion = j(209, "void", ["pointer", "pointer", "int32", "int32", "pointer"], function(e2, t2, n2, r2, o2) {
    e2(this.handle, t2, n2, r2, o2);
  }), f.prototype.setShortArrayRegion = j(210, "void", ["pointer", "pointer", "int32", "int32", "pointer"], function(e2, t2, n2, r2, o2) {
    e2(this.handle, t2, n2, r2, o2);
  }), f.prototype.setIntArrayRegion = j(211, "void", ["pointer", "pointer", "int32", "int32", "pointer"], function(e2, t2, n2, r2, o2) {
    e2(this.handle, t2, n2, r2, o2);
  }), f.prototype.setLongArrayRegion = j(212, "void", ["pointer", "pointer", "int32", "int32", "pointer"], function(e2, t2, n2, r2, o2) {
    e2(this.handle, t2, n2, r2, o2);
  }), f.prototype.setFloatArrayRegion = j(213, "void", ["pointer", "pointer", "int32", "int32", "pointer"], function(e2, t2, n2, r2, o2) {
    e2(this.handle, t2, n2, r2, o2);
  }), f.prototype.setDoubleArrayRegion = j(214, "void", ["pointer", "pointer", "int32", "int32", "pointer"], function(e2, t2, n2, r2, o2) {
    e2(this.handle, t2, n2, r2, o2);
  }), f.prototype.registerNatives = j(215, "int32", ["pointer", "pointer", "pointer", "int32"], function(e2, t2, n2, r2) {
    return e2(this.handle, t2, n2, r2);
  }), f.prototype.monitorEnter = j(217, "int32", ["pointer", "pointer"], function(e2, t2) {
    return e2(this.handle, t2);
  }), f.prototype.monitorExit = j(218, "int32", ["pointer", "pointer"], function(e2, t2) {
    return e2(this.handle, t2);
  }), f.prototype.getDirectBufferAddress = j(230, "pointer", ["pointer", "pointer"], function(e2, t2) {
    return e2(this.handle, t2);
  }), f.prototype.getObjectRefType = j(232, "int32", ["pointer", "pointer"], function(e2, t2) {
    return e2(this.handle, t2);
  });
  const M = /* @__PURE__ */ new Map();
  function I(e2, t2, n2, r2) {
    return A(this, "p", x, e2, t2, n2, r2);
  }
  function R(e2, t2, n2, r2) {
    return A(this, "v", T, e2, t2, n2, r2);
  }
  function P(e2, t2, n2, r2) {
    return A(this, "n", U, e2, t2, n2, r2);
  }
  function A(e2, t2, n2, r2, o2, i2, a2) {
    if (void 0 !== a2) return n2(e2, r2, o2, i2, a2);
    const s2 = [r2, t2, o2].concat(i2).join("|");
    let l2 = M.get(s2);
    return void 0 === l2 && (l2 = n2(e2, r2, o2, i2, S), M.set(s2, l2)), l2;
  }
  function x(e2, t2, n2, r2, o2) {
    return new NativeFunction(C(e2).add(t2 * _).readPointer(), n2, ["pointer", "pointer", "pointer"].concat(r2), o2);
  }
  function T(e2, t2, n2, r2, o2) {
    return new NativeFunction(C(e2).add(t2 * _).readPointer(), n2, ["pointer", "pointer", "pointer", "..."].concat(r2), o2);
  }
  function U(e2, t2, n2, r2, o2) {
    return new NativeFunction(C(e2).add(t2 * _).readPointer(), n2, ["pointer", "pointer", "pointer", "pointer", "..."].concat(r2), o2);
  }
  f.prototype.constructor = function(e2, t2) {
    return R.call(this, 28, "pointer", e2, t2);
  }, f.prototype.vaMethod = function(e2, t2, n2) {
    const r2 = m[e2];
    if (void 0 === r2) throw new Error("Unsupported type: " + e2);
    return R.call(this, r2, e2, t2, n2);
  }, f.prototype.nonvirtualVaMethod = function(e2, t2, n2) {
    const r2 = g[e2];
    if (void 0 === r2) throw new Error("Unsupported type: " + e2);
    return P.call(this, r2, e2, t2, n2);
  }, f.prototype.staticVaMethod = function(e2, t2, n2) {
    const r2 = b[e2];
    if (void 0 === r2) throw new Error("Unsupported type: " + e2);
    return R.call(this, r2, e2, t2, n2);
  }, f.prototype.getField = function(e2) {
    const t2 = y[e2];
    if (void 0 === t2) throw new Error("Unsupported type: " + e2);
    return I.call(this, t2, e2, []);
  }, f.prototype.getStaticField = function(e2) {
    const t2 = w[e2];
    if (void 0 === t2) throw new Error("Unsupported type: " + e2);
    return I.call(this, t2, e2, []);
  }, f.prototype.setField = function(e2) {
    const t2 = v[e2];
    if (void 0 === t2) throw new Error("Unsupported type: " + e2);
    return I.call(this, t2, "void", [e2]);
  }, f.prototype.setStaticField = function(e2) {
    const t2 = E[e2];
    if (void 0 === t2) throw new Error("Unsupported type: " + e2);
    return I.call(this, t2, "void", [e2]);
  };
  let O = null;
  f.prototype.javaLangClass = function() {
    if (null === O) {
      const e2 = this.findClass("java/lang/Class");
      try {
        const t2 = this.getMethodId.bind(this, e2);
        O = { handle: k(this.newGlobalRef(e2)), getName: t2("getName", "()Ljava/lang/String;"), getSimpleName: t2("getSimpleName", "()Ljava/lang/String;"), getGenericSuperclass: t2("getGenericSuperclass", "()Ljava/lang/reflect/Type;"), getDeclaredConstructors: t2("getDeclaredConstructors", "()[Ljava/lang/reflect/Constructor;"), getDeclaredMethods: t2("getDeclaredMethods", "()[Ljava/lang/reflect/Method;"), getDeclaredFields: t2("getDeclaredFields", "()[Ljava/lang/reflect/Field;"), isArray: t2("isArray", "()Z"), isPrimitive: t2("isPrimitive", "()Z"), isInterface: t2("isInterface", "()Z"), getComponentType: t2("getComponentType", "()Ljava/lang/Class;") };
      } finally {
        this.deleteLocalRef(e2);
      }
    }
    return O;
  };
  let F = null;
  f.prototype.javaLangObject = function() {
    if (null === F) {
      const e2 = this.findClass("java/lang/Object");
      try {
        const t2 = this.getMethodId.bind(this, e2);
        F = { handle: k(this.newGlobalRef(e2)), toString: t2("toString", "()Ljava/lang/String;"), getClass: t2("getClass", "()Ljava/lang/Class;") };
      } finally {
        this.deleteLocalRef(e2);
      }
    }
    return F;
  };
  let D = null;
  f.prototype.javaLangReflectConstructor = function() {
    if (null === D) {
      const e2 = this.findClass("java/lang/reflect/Constructor");
      try {
        D = { getGenericParameterTypes: this.getMethodId(e2, "getGenericParameterTypes", "()[Ljava/lang/reflect/Type;") };
      } finally {
        this.deleteLocalRef(e2);
      }
    }
    return D;
  };
  let z = null;
  f.prototype.javaLangReflectMethod = function() {
    if (null === z) {
      const e2 = this.findClass("java/lang/reflect/Method");
      try {
        const t2 = this.getMethodId.bind(this, e2);
        z = { getName: t2("getName", "()Ljava/lang/String;"), getGenericParameterTypes: t2("getGenericParameterTypes", "()[Ljava/lang/reflect/Type;"), getParameterTypes: t2("getParameterTypes", "()[Ljava/lang/Class;"), getGenericReturnType: t2("getGenericReturnType", "()Ljava/lang/reflect/Type;"), getGenericExceptionTypes: t2("getGenericExceptionTypes", "()[Ljava/lang/reflect/Type;"), getModifiers: t2("getModifiers", "()I"), isVarArgs: t2("isVarArgs", "()Z") };
      } finally {
        this.deleteLocalRef(e2);
      }
    }
    return z;
  };
  let V = null;
  f.prototype.javaLangReflectField = function() {
    if (null === V) {
      const e2 = this.findClass("java/lang/reflect/Field");
      try {
        const t2 = this.getMethodId.bind(this, e2);
        V = { getName: t2("getName", "()Ljava/lang/String;"), getType: t2("getType", "()Ljava/lang/Class;"), getGenericType: t2("getGenericType", "()Ljava/lang/reflect/Type;"), getModifiers: t2("getModifiers", "()I"), toString: t2("toString", "()Ljava/lang/String;") };
      } finally {
        this.deleteLocalRef(e2);
      }
    }
    return V;
  };
  let $ = null;
  f.prototype.javaLangReflectTypeVariable = function() {
    if (null === $) {
      const e2 = this.findClass("java/lang/reflect/TypeVariable");
      try {
        const t2 = this.getMethodId.bind(this, e2);
        $ = { handle: k(this.newGlobalRef(e2)), getName: t2("getName", "()Ljava/lang/String;"), getBounds: t2("getBounds", "()[Ljava/lang/reflect/Type;"), getGenericDeclaration: t2("getGenericDeclaration", "()Ljava/lang/reflect/GenericDeclaration;") };
      } finally {
        this.deleteLocalRef(e2);
      }
    }
    return $;
  };
  let J = null;
  f.prototype.javaLangReflectWildcardType = function() {
    if (null === J) {
      const e2 = this.findClass("java/lang/reflect/WildcardType");
      try {
        const t2 = this.getMethodId.bind(this, e2);
        J = { handle: k(this.newGlobalRef(e2)), getLowerBounds: t2("getLowerBounds", "()[Ljava/lang/reflect/Type;"), getUpperBounds: t2("getUpperBounds", "()[Ljava/lang/reflect/Type;") };
      } finally {
        this.deleteLocalRef(e2);
      }
    }
    return J;
  };
  let B = null;
  f.prototype.javaLangReflectGenericArrayType = function() {
    if (null === B) {
      const e2 = this.findClass("java/lang/reflect/GenericArrayType");
      try {
        B = { handle: k(this.newGlobalRef(e2)), getGenericComponentType: this.getMethodId(e2, "getGenericComponentType", "()Ljava/lang/reflect/Type;") };
      } finally {
        this.deleteLocalRef(e2);
      }
    }
    return B;
  };
  let G = null;
  f.prototype.javaLangReflectParameterizedType = function() {
    if (null === G) {
      const e2 = this.findClass("java/lang/reflect/ParameterizedType");
      try {
        const t2 = this.getMethodId.bind(this, e2);
        G = { handle: k(this.newGlobalRef(e2)), getActualTypeArguments: t2("getActualTypeArguments", "()[Ljava/lang/reflect/Type;"), getRawType: t2("getRawType", "()Ljava/lang/reflect/Type;"), getOwnerType: t2("getOwnerType", "()Ljava/lang/reflect/Type;") };
      } finally {
        this.deleteLocalRef(e2);
      }
    }
    return G;
  };
  let Z = null;
  f.prototype.javaLangString = function() {
    if (null === Z) {
      const e2 = this.findClass("java/lang/String");
      try {
        Z = { handle: k(this.newGlobalRef(e2)) };
      } finally {
        this.deleteLocalRef(e2);
      }
    }
    return Z;
  }, f.prototype.getClassName = function(e2) {
    const t2 = this.vaMethod("pointer", [])(this.handle, e2, this.javaLangClass().getName);
    try {
      return this.stringFromJni(t2);
    } finally {
      this.deleteLocalRef(t2);
    }
  }, f.prototype.getObjectClassName = function(e2) {
    const t2 = this.getObjectClass(e2);
    try {
      return this.getClassName(t2);
    } finally {
      this.deleteLocalRef(t2);
    }
  }, f.prototype.getActualTypeArgument = function(e2) {
    const t2 = this.vaMethod("pointer", [])(this.handle, e2, this.javaLangReflectParameterizedType().getActualTypeArguments);
    if (this.throwIfExceptionPending(), !t2.isNull()) try {
      return this.getTypeNameFromFirstTypeElement(t2);
    } finally {
      this.deleteLocalRef(t2);
    }
  }, f.prototype.getTypeNameFromFirstTypeElement = function(e2) {
    if (!(this.getArrayLength(e2) > 0)) return "java.lang.Object";
    {
      const t2 = this.getObjectArrayElement(e2, 0);
      try {
        return this.getTypeName(t2);
      } finally {
        this.deleteLocalRef(t2);
      }
    }
  }, f.prototype.getTypeName = function(e2, t2) {
    const n2 = this.vaMethod("pointer", []);
    if (this.isInstanceOf(e2, this.javaLangClass().handle)) return this.getClassName(e2);
    if (this.isInstanceOf(e2, this.javaLangReflectGenericArrayType().handle)) return this.getArrayTypeName(e2);
    if (this.isInstanceOf(e2, this.javaLangReflectParameterizedType().handle)) {
      const r2 = n2(this.handle, e2, this.javaLangReflectParameterizedType().getRawType);
      let o2;
      this.throwIfExceptionPending();
      try {
        o2 = this.getTypeName(r2);
      } finally {
        this.deleteLocalRef(r2);
      }
      return t2 && (o2 += "<" + this.getActualTypeArgument(e2) + ">"), o2;
    }
    return this.isInstanceOf(e2, this.javaLangReflectTypeVariable().handle) || this.isInstanceOf(e2, this.javaLangReflectWildcardType().handle), "java.lang.Object";
  }, f.prototype.getArrayTypeName = function(e2) {
    const t2 = this.vaMethod("pointer", []);
    if (this.isInstanceOf(e2, this.javaLangClass().handle)) return this.getClassName(e2);
    if (!this.isInstanceOf(e2, this.javaLangReflectGenericArrayType().handle)) return "[Ljava.lang.Object;";
    {
      const n2 = t2(this.handle, e2, this.javaLangReflectGenericArrayType().getGenericComponentType);
      this.throwIfExceptionPending();
      try {
        return "[L" + this.getTypeName(n2) + ";";
      } finally {
        this.deleteLocalRef(n2);
      }
    }
  }, f.prototype.stringFromJni = function(e2) {
    const t2 = this.getStringChars(e2);
    if (t2.isNull()) throw new Error("Unable to access string");
    try {
      const n2 = this.getStringLength(e2);
      return t2.readUtf16String(n2);
    } finally {
      this.releaseStringChars(e2, t2);
    }
  };
  const H = Process.pointerSize, q = Process.getCurrentThreadId(), W = /* @__PURE__ */ new Map(), K = /* @__PURE__ */ new Map();
  function Q(e2) {
    const t2 = e2.vm;
    let n2 = null, r2 = null, i2 = null;
    function a2(e3) {
      const t3 = K.get(e3);
      return void 0 === t3 ? null : t3[0];
    }
    this.handle = t2, this.perform = function(e3) {
      const t3 = Process.getCurrentThreadId(), n3 = a2(t3);
      if (null !== n3) return e3(n3);
      let r3 = this._tryGetEnv();
      const o2 = null !== r3;
      o2 || (r3 = this.attachCurrentThread(), W.set(t3, true)), this.link(t3, r3);
      try {
        return e3(r3);
      } finally {
        const e4 = t3 === q;
        if (e4 || this.unlink(t3), !o2 && !e4) {
          const e5 = W.get(t3);
          W.delete(t3), e5 && this.detachCurrentThread();
        }
      }
    }, this.attachCurrentThread = function() {
      const e3 = Memory.alloc(H);
      return o("VM::AttachCurrentThread", n2(t2, e3, NULL)), new f(e3.readPointer(), this);
    }, this.detachCurrentThread = function() {
      o("VM::DetachCurrentThread", r2(t2));
    }, this.preventDetachDueToClassLoader = function() {
      const e3 = Process.getCurrentThreadId();
      W.has(e3) && W.set(e3, false);
    }, this.getEnv = function() {
      const e3 = a2(Process.getCurrentThreadId());
      if (null !== e3) return e3;
      const n3 = Memory.alloc(H), r3 = i2(t2, n3, 65542);
      if (-2 === r3) throw new Error("Current thread is not attached to the Java VM; please move this code inside a Java.perform() callback");
      return o("VM::GetEnv", r3), new f(n3.readPointer(), this);
    }, this.tryGetEnv = function() {
      const e3 = a2(Process.getCurrentThreadId());
      return null !== e3 ? e3 : this._tryGetEnv();
    }, this._tryGetEnv = function() {
      const e3 = this.tryGetEnvHandle(65542);
      return null === e3 ? null : new f(e3, this);
    }, this.tryGetEnvHandle = function(e3) {
      const n3 = Memory.alloc(H);
      return 0 !== i2(t2, n3, e3) ? null : n3.readPointer();
    }, this.makeHandleDestructor = function(e3) {
      return () => {
        this.perform((t3) => {
          t3.deleteGlobalRef(e3);
        });
      };
    }, this.link = function(e3, t3) {
      const n3 = K.get(e3);
      void 0 === n3 ? K.set(e3, [t3, 1]) : n3[1]++;
    }, this.unlink = function(e3) {
      const t3 = K.get(e3);
      1 === t3[1] ? K.delete(e3) : t3[1]--;
    }, function() {
      const e3 = t2.readPointer(), o2 = { exceptions: "propagate" };
      n2 = new NativeFunction(e3.add(4 * H).readPointer(), "int32", ["pointer", "pointer", "pointer"], o2), r2 = new NativeFunction(e3.add(5 * H).readPointer(), "int32", ["pointer"], o2), i2 = new NativeFunction(e3.add(6 * H).readPointer(), "int32", ["pointer", "pointer", "int32"], o2);
    }.call(this);
  }
  Q.dispose = function(e2) {
    true === W.get(q) && (W.delete(q), e2.detachCurrentThread());
  };
  const X = Process.pointerSize, { readU32: Y, readPointer: ee, writeU32: te, writePointer: ne } = NativePointer.prototype, re = 256, oe = ptr(1).not(), ie = 17 * X, ae = 18 * X, se = 2147483648, le = 3 * X, ce = 3 * X, de = p(function(e2) {
    const t2 = e2.vm, n2 = e2.artRuntime, r2 = 4 === X ? 200 : 384, o2 = r2 + 100 * X, i2 = be(), a2 = ge(), { isApiLevel34OrApexEquivalent: s2 } = e2;
    let l2 = null;
    for (let e3 = r2; e3 !== o2; e3 += X) {
      if (n2.add(e3).readPointer().equals(t2)) {
        let t3, r3 = null;
        i2 >= 33 || "Tiramisu" === a2 || s2 ? (t3 = [e3 - 4 * X], r3 = e3 - X) : i2 >= 30 || "R" === a2 ? (t3 = [e3 - 3 * X, e3 - 4 * X], r3 = e3 - X) : t3 = i2 >= 29 ? [e3 - 2 * X] : i2 >= 27 ? [e3 - le - 3 * X] : [e3 - le - 2 * X];
        for (const e4 of t3) {
          const t4 = e4 - X, o3 = t4 - X;
          let a3;
          a3 = s2 ? o3 - 9 * X : i2 >= 24 ? o3 - 8 * X : i2 >= 23 ? o3 - 7 * X : o3 - 4 * X;
          const c3 = { offset: { heap: a3, threadList: o3, internTable: t4, classLinker: e4, jniIdManager: r3 } };
          if (null !== Ze(n2, c3)) {
            l2 = c3;
            break;
          }
        }
        break;
      }
    }
    if (null === l2) throw new Error("Unable to determine Runtime field offsets");
    const c2 = ye() >= 36e7;
    return l2.offset.instrumentation = c2 ? function(e3) {
      const t3 = e3["art::Runtime::DeoptimizeBootImage"];
      if (void 0 === t3) return null;
      return h(t3, $e[Process.arch], { limit: 30 });
    }(e2) : function(e3) {
      const t3 = e3["art::Runtime::DeoptimizeBootImage"];
      if (void 0 === t3) return null;
      return h(t3, ze[Process.arch], { limit: 30 });
    }(e2), l2.offset.jniIdsIndirection = function(e3) {
      const t3 = e3.find("_ZN3art7Runtime12SetJniIdTypeENS_9JniIdTypeE");
      if (null === t3) return null;
      const n3 = h(t3, Be[Process.arch], { limit: 20 });
      if (null === n3) throw new Error("Unable to determine Runtime.jni_ids_indirection_ offset");
      return n3;
    }(e2), l2;
  }), ue = p(function() {
    const e2 = { "4-21": 136, "4-22": 136, "4-23": 172, "4-24": 196, "4-25": 196, "4-26": 196, "4-27": 196, "4-28": 212, "4-29": 172, "4-30": 180, "4-31": 180, "8-21": 224, "8-22": 224, "8-23": 296, "8-24": 344, "8-25": 344, "8-26": 352, "8-27": 352, "8-28": 392, "8-29": 328, "8-30": 336, "8-31": 336 }[`${X}-${be()}`];
    if (void 0 === e2) throw new Error("Unable to determine Instrumentation field offsets");
    return { offset: { forcedInterpretOnly: 4, deoptimizationEnabled: e2 } };
  }), he = p(function(e2) {
    const t2 = Fe();
    let n2;
    return e2.perform((e3) => {
      const r2 = e3.findClass("android/os/Process"), o2 = Nt(e3.getStaticMethodId(r2, "getElapsedCpuTime", "()J"));
      e3.deleteLocalRef(r2);
      const i2 = Process.getModuleByName("libandroid_runtime.so"), a2 = i2.base, s2 = a2.add(i2.size), l2 = be(), c2 = l2 <= 21 ? 8 : X;
      let d2 = null, u2 = null, h2 = 2;
      for (let e4 = 0; 64 !== e4 && 0 !== h2; e4 += 4) {
        const t3 = o2.add(e4);
        if (null === d2) {
          const n3 = t3.readPointer();
          n3.compare(a2) >= 0 && n3.compare(s2) < 0 && (d2 = e4, h2--);
        }
        if (null === u2) {
          281 == (2950692863 & t3.readU32()) && (u2 = e4, h2--);
        }
      }
      if (0 !== h2) throw new Error("Unable to determine ArtMethod field offsets");
      const p2 = d2 + c2;
      n2 = { size: l2 <= 21 ? p2 + 32 : p2 + X, offset: { jniCode: d2, quickCode: p2, accessFlags: u2 } }, "artInterpreterToCompiledCodeBridge" in t2 && (n2.offset.interpreterCode = d2 - c2);
    }), n2;
  }), pe = p(function(e2) {
    const t2 = be();
    let n2;
    return e2.perform((e3) => {
      const r2 = Xe(e3), o2 = e3.handle;
      let i2 = null, a2 = null, s2 = null, l2 = null, c2 = null, d2 = null;
      for (let e4 = 144; 256 !== e4; e4 += X) {
        if (r2.add(e4).readPointer().equals(o2)) {
          a2 = e4 - 6 * X, c2 = e4 - 4 * X, d2 = e4 + 2 * X, t2 <= 22 && (a2 -= X, i2 = a2 - X - 72 - 12, s2 = e4 + 6 * X, c2 -= X, d2 -= X), l2 = e4 + 9 * X, t2 <= 22 && (l2 += 2 * X + 4, 8 === X && (l2 += 4)), t2 >= 23 && (l2 += X);
          break;
        }
      }
      if (null === l2) throw new Error("Unable to determine ArtThread field offsets");
      n2 = { offset: { isExceptionReportedToInstrumentation: i2, exception: a2, throwLocation: s2, topHandleScope: l2, managedStack: c2, self: d2 } };
    }), n2;
  }), fe = p(function() {
    return be() >= 23 ? { offset: { topQuickFrame: 0, link: X } } : { offset: { topQuickFrame: 2 * X, link: 0 } };
  }), _e = p(function(e2, t2) {
    const n2 = new NativeCallback(ot, "void", ["pointer"]);
    return Jt(e2, t2, n2);
  }), me = p(function() {
    return nt("ro.build.version.release");
  }), ge = p(function() {
    return nt("ro.build.version.codename");
  }), be = p(function() {
    return parseInt(nt("ro.build.version.sdk"), 10);
  }), ye = p(function() {
    try {
      const e2 = File.readAllText("/proc/self/mountinfo");
      let t2 = null;
      const n2 = /* @__PURE__ */ new Map();
      for (const r3 of e2.trimEnd().split("\n")) {
        const e3 = r3.split(" "), o2 = e3[4];
        if (!o2.startsWith("/apex/com.android.art")) continue;
        const i2 = e3[10];
        o2.includes("@") ? n2.set(i2, o2.split("@")[1]) : t2 = i2;
      }
      const r2 = n2.get(t2);
      return void 0 !== r2 ? parseInt(r2) : Ye();
    } catch {
      return Ye();
    }
  }), ve = p(function(e2) {
    let t2 = NULL;
    switch (Process.arch) {
      case "ia32":
        t2 = ft(32, (t3) => {
          t3.putMovRegRegOffsetPtr("ecx", "esp", 4), t3.putMovRegRegOffsetPtr("edx", "esp", 8), t3.putCallAddressWithArguments(e2, ["ecx", "edx"]), t3.putMovRegReg("esp", "ebp"), t3.putPopReg("ebp"), t3.putRet();
        });
        break;
      case "x64":
        t2 = ft(32, (t3) => {
          t3.putPushReg("rdi"), t3.putCallAddressWithArguments(e2, ["rsi"]), t3.putPopReg("rdi"), t3.putMovRegPtrReg("rdi", "rax"), t3.putMovRegOffsetPtrReg("rdi", 8, "edx"), t3.putRet();
        });
        break;
      case "arm":
        t2 = ft(16, (t3) => {
          t3.putCallAddressWithArguments(e2, ["r0", "r1"]), t3.putPopRegs(["r0", "lr"]), t3.putMovRegReg("pc", "lr");
        });
        break;
      case "arm64":
        t2 = ft(64, (t3) => {
          t3.putPushRegReg("x0", "lr"), t3.putCallAddressWithArguments(e2, ["x1"]), t3.putPopRegReg("x2", "lr"), t3.putStrRegRegOffset("x0", "x2", 0), t3.putStrRegRegOffset("w1", "x2", 8), t3.putRet();
        });
    }
    return new NativeFunction(t2, "void", ["pointer", "pointer"], Ee);
  }), we = "ia32" === Process.arch ? function(e2, t2) {
    const n2 = new NativeFunction(e2, "void", ["pointer"].concat(t2), Ee);
    return function() {
      const e3 = Memory.alloc(X);
      return n2(e3, ...arguments), e3.readPointer();
    };
  } : function(e2, t2) {
    return new NativeFunction(e2, "pointer", t2, Ee);
  }, Ee = { exceptions: "propagate" }, Se = {};
  let Ne = null, Le = null, ke = null, Ce = null;
  const je = [], Me = /* @__PURE__ */ new Map(), Ie = [];
  let Re = null, Pe = 0, Ae = false, xe = false, Te = null, Ue = null, Oe = null;
  function Fe() {
    return null === Ne && (Ne = function() {
      const e2 = Process.enumerateModules().filter((e3) => /^lib(art|dvm).so$/.test(e3.name)).filter((e3) => !/\/system\/fake-libs/.test(e3.path));
      if (0 === e2.length) return null;
      const t2 = e2[0], n2 = -1 !== t2.name.indexOf("art") ? "art" : "dalvik", r2 = "art" === n2, i2 = { module: t2, find(e3) {
        const { module: t3 } = this;
        let n3 = t3.findExportByName(e3);
        return null === n3 && (n3 = t3.findSymbolByName(e3)), n3;
      }, flavor: n2, addLocalReference: null };
      i2.isApiLevel34OrApexEquivalent = r2 && (null !== i2.find("_ZN3art7AppInfo29GetPrimaryApkReferenceProfileEv") || null !== i2.find("_ZN3art6Thread15RunFlipFunctionEPS0_"));
      const a2 = r2 ? { functions: { JNI_GetCreatedJavaVMs: ["JNI_GetCreatedJavaVMs", "int", ["pointer", "int", "pointer"]], artInterpreterToCompiledCodeBridge: function(e3) {
        this.artInterpreterToCompiledCodeBridge = e3;
      }, _ZN3art9JavaVMExt12AddGlobalRefEPNS_6ThreadENS_6ObjPtrINS_6mirror6ObjectEEE: ["art::JavaVMExt::AddGlobalRef", "pointer", ["pointer", "pointer", "pointer"]], _ZN3art9JavaVMExt12AddGlobalRefEPNS_6ThreadEPNS_6mirror6ObjectE: ["art::JavaVMExt::AddGlobalRef", "pointer", ["pointer", "pointer", "pointer"]], _ZN3art17ReaderWriterMutex13ExclusiveLockEPNS_6ThreadE: ["art::ReaderWriterMutex::ExclusiveLock", "void", ["pointer", "pointer"]], _ZN3art17ReaderWriterMutex15ExclusiveUnlockEPNS_6ThreadE: ["art::ReaderWriterMutex::ExclusiveUnlock", "void", ["pointer", "pointer"]], _ZN3art22IndirectReferenceTable3AddEjPNS_6mirror6ObjectE: function(e3) {
        this["art::IndirectReferenceTable::Add"] = new NativeFunction(e3, "pointer", ["pointer", "uint", "pointer"], Ee);
      }, _ZN3art22IndirectReferenceTable3AddENS_15IRTSegmentStateENS_6ObjPtrINS_6mirror6ObjectEEE: function(e3) {
        this["art::IndirectReferenceTable::Add"] = new NativeFunction(e3, "pointer", ["pointer", "uint", "pointer"], Ee);
      }, _ZN3art9JavaVMExt12DecodeGlobalEPv: function(e3) {
        let t3;
        t3 = be() >= 26 ? we(e3, ["pointer", "pointer"]) : new NativeFunction(e3, "pointer", ["pointer", "pointer"], Ee), this["art::JavaVMExt::DecodeGlobal"] = function(e4, n3, r3) {
          return t3(e4, r3);
        };
      }, _ZN3art9JavaVMExt12DecodeGlobalEPNS_6ThreadEPv: ["art::JavaVMExt::DecodeGlobal", "pointer", ["pointer", "pointer", "pointer"]], _ZNK3art6Thread19DecodeGlobalJObjectEP8_jobject: ["art::Thread::DecodeJObject", "pointer", ["pointer", "pointer"]], _ZNK3art6Thread13DecodeJObjectEP8_jobject: ["art::Thread::DecodeJObject", "pointer", ["pointer", "pointer"]], _ZN3art10ThreadList10SuspendAllEPKcb: ["art::ThreadList::SuspendAll", "void", ["pointer", "pointer", "bool"]], _ZN3art10ThreadList10SuspendAllEv: function(e3) {
        const t3 = new NativeFunction(e3, "void", ["pointer"], Ee);
        this["art::ThreadList::SuspendAll"] = function(e4, n3, r3) {
          return t3(e4);
        };
      }, _ZN3art10ThreadList9ResumeAllEv: ["art::ThreadList::ResumeAll", "void", ["pointer"]], _ZN3art11ClassLinker12VisitClassesEPNS_12ClassVisitorE: ["art::ClassLinker::VisitClasses", "void", ["pointer", "pointer"]], _ZN3art11ClassLinker12VisitClassesEPFbPNS_6mirror5ClassEPvES4_: function(e3) {
        const t3 = new NativeFunction(e3, "void", ["pointer", "pointer", "pointer"], Ee);
        this["art::ClassLinker::VisitClasses"] = function(e4, n3) {
          t3(e4, n3, NULL);
        };
      }, _ZNK3art11ClassLinker17VisitClassLoadersEPNS_18ClassLoaderVisitorE: ["art::ClassLinker::VisitClassLoaders", "void", ["pointer", "pointer"]], _ZN3art2gc4Heap12VisitObjectsEPFvPNS_6mirror6ObjectEPvES5_: ["art::gc::Heap::VisitObjects", "void", ["pointer", "pointer", "pointer"]], _ZN3art2gc4Heap12GetInstancesERNS_24VariableSizedHandleScopeENS_6HandleINS_6mirror5ClassEEEiRNSt3__16vectorINS4_INS5_6ObjectEEENS8_9allocatorISB_EEEE: ["art::gc::Heap::GetInstances", "void", ["pointer", "pointer", "pointer", "int", "pointer"]], _ZN3art2gc4Heap12GetInstancesERNS_24VariableSizedHandleScopeENS_6HandleINS_6mirror5ClassEEEbiRNSt3__16vectorINS4_INS5_6ObjectEEENS8_9allocatorISB_EEEE: function(e3) {
        const t3 = new NativeFunction(e3, "void", ["pointer", "pointer", "pointer", "bool", "int", "pointer"], Ee);
        this["art::gc::Heap::GetInstances"] = function(e4, n3, r3, o2, i3) {
          t3(e4, n3, r3, 0, o2, i3);
        };
      }, _ZN3art12StackVisitorC2EPNS_6ThreadEPNS_7ContextENS0_13StackWalkKindEjb: ["art::StackVisitor::StackVisitor", "void", ["pointer", "pointer", "pointer", "uint", "uint", "bool"]], _ZN3art12StackVisitorC2EPNS_6ThreadEPNS_7ContextENS0_13StackWalkKindEmb: ["art::StackVisitor::StackVisitor", "void", ["pointer", "pointer", "pointer", "uint", "size_t", "bool"]], _ZN3art12StackVisitor9WalkStackILNS0_16CountTransitionsE0EEEvb: ["art::StackVisitor::WalkStack", "void", ["pointer", "bool"]], _ZNK3art12StackVisitor9GetMethodEv: ["art::StackVisitor::GetMethod", "pointer", ["pointer"]], _ZNK3art12StackVisitor16DescribeLocationEv: function(e3) {
        this["art::StackVisitor::DescribeLocation"] = Ht(e3, ["pointer"]);
      }, _ZNK3art12StackVisitor24GetCurrentQuickFrameInfoEv: function(e3) {
        var t3;
        this["art::StackVisitor::GetCurrentQuickFrameInfo"] = (t3 = e3, function(e4) {
          const n3 = Memory.alloc(12);
          return ve(t3)(n3, e4), { frameSizeInBytes: n3.readU32(), coreSpillMask: n3.add(4).readU32(), fpSpillMask: n3.add(8).readU32() };
        });
      }, _ZN3art7Context6CreateEv: ["art::Context::Create", "pointer", []], _ZN3art6Thread18GetLongJumpContextEv: ["art::Thread::GetLongJumpContext", "pointer", ["pointer"]], _ZN3art6mirror5Class13GetDescriptorEPNSt3__112basic_stringIcNS2_11char_traitsIcEENS2_9allocatorIcEEEE: function(e3) {
        this["art::mirror::Class::GetDescriptor"] = e3;
      }, _ZN3art6mirror5Class11GetLocationEv: function(e3) {
        this["art::mirror::Class::GetLocation"] = Ht(e3, ["pointer"]);
      }, _ZN3art9ArtMethod12PrettyMethodEb: function(e3) {
        this["art::ArtMethod::PrettyMethod"] = Ht(e3, ["pointer", "bool"]);
      }, _ZN3art12PrettyMethodEPNS_9ArtMethodEb: function(e3) {
        this["art::ArtMethod::PrettyMethodNullSafe"] = Ht(e3, ["pointer", "bool"]);
      }, _ZN3art6Thread14CurrentFromGdbEv: ["art::Thread::CurrentFromGdb", "pointer", []], _ZN3art6mirror6Object5CloneEPNS_6ThreadE: function(e3) {
        this["art::mirror::Object::Clone"] = new NativeFunction(e3, "pointer", ["pointer", "pointer"], Ee);
      }, _ZN3art6mirror6Object5CloneEPNS_6ThreadEm: function(e3) {
        const t3 = new NativeFunction(e3, "pointer", ["pointer", "pointer", "pointer"], Ee);
        this["art::mirror::Object::Clone"] = function(e4, n3) {
          const r3 = NULL;
          return t3(e4, n3, r3);
        };
      }, _ZN3art6mirror6Object5CloneEPNS_6ThreadEj: function(e3) {
        const t3 = new NativeFunction(e3, "pointer", ["pointer", "pointer", "uint"], Ee);
        this["art::mirror::Object::Clone"] = function(e4, n3) {
          return t3(e4, n3, 0);
        };
      }, _ZN3art3Dbg14SetJdwpAllowedEb: ["art::Dbg::SetJdwpAllowed", "void", ["bool"]], _ZN3art3Dbg13ConfigureJdwpERKNS_4JDWP11JdwpOptionsE: ["art::Dbg::ConfigureJdwp", "void", ["pointer"]], _ZN3art31InternalDebuggerControlCallback13StartDebuggerEv: ["art::InternalDebuggerControlCallback::StartDebugger", "void", ["pointer"]], _ZN3art3Dbg9StartJdwpEv: ["art::Dbg::StartJdwp", "void", []], _ZN3art3Dbg8GoActiveEv: ["art::Dbg::GoActive", "void", []], _ZN3art3Dbg21RequestDeoptimizationERKNS_21DeoptimizationRequestE: ["art::Dbg::RequestDeoptimization", "void", ["pointer"]], _ZN3art3Dbg20ManageDeoptimizationEv: ["art::Dbg::ManageDeoptimization", "void", []], _ZN3art15instrumentation15Instrumentation20EnableDeoptimizationEv: ["art::Instrumentation::EnableDeoptimization", "void", ["pointer"]], _ZN3art15instrumentation15Instrumentation20DeoptimizeEverythingEPKc: ["art::Instrumentation::DeoptimizeEverything", "void", ["pointer", "pointer"]], _ZN3art15instrumentation15Instrumentation20DeoptimizeEverythingEv: function(e3) {
        const t3 = new NativeFunction(e3, "void", ["pointer"], Ee);
        this["art::Instrumentation::DeoptimizeEverything"] = function(e4, n3) {
          t3(e4);
        };
      }, _ZN3art7Runtime19DeoptimizeBootImageEv: ["art::Runtime::DeoptimizeBootImage", "void", ["pointer"]], _ZN3art15instrumentation15Instrumentation10DeoptimizeEPNS_9ArtMethodE: ["art::Instrumentation::Deoptimize", "void", ["pointer", "pointer"]], _ZN3art3jni12JniIdManager14DecodeMethodIdEP10_jmethodID: ["art::jni::JniIdManager::DecodeMethodId", "pointer", ["pointer", "pointer"]], _ZN3art3jni12JniIdManager13DecodeFieldIdEP9_jfieldID: ["art::jni::JniIdManager::DecodeFieldId", "pointer", ["pointer", "pointer"]], _ZN3art11interpreter18GetNterpEntryPointEv: ["art::interpreter::GetNterpEntryPoint", "pointer", []], _ZN3art7Monitor17TranslateLocationEPNS_9ArtMethodEjPPKcPi: ["art::Monitor::TranslateLocation", "void", ["pointer", "uint32", "pointer", "pointer"]] }, variables: { _ZN3art3Dbg9gRegistryE: function(e3) {
        this.isJdwpStarted = () => !e3.readPointer().isNull();
      }, _ZN3art3Dbg15gDebuggerActiveE: function(e3) {
        this.isDebuggerActive = () => !!e3.readU8();
      } }, optionals: /* @__PURE__ */ new Set(["artInterpreterToCompiledCodeBridge", "_ZN3art9JavaVMExt12AddGlobalRefEPNS_6ThreadENS_6ObjPtrINS_6mirror6ObjectEEE", "_ZN3art9JavaVMExt12AddGlobalRefEPNS_6ThreadEPNS_6mirror6ObjectE", "_ZN3art9JavaVMExt12DecodeGlobalEPv", "_ZN3art9JavaVMExt12DecodeGlobalEPNS_6ThreadEPv", "_ZNK3art6Thread19DecodeGlobalJObjectEP8_jobject", "_ZNK3art6Thread13DecodeJObjectEP8_jobject", "_ZN3art10ThreadList10SuspendAllEPKcb", "_ZN3art10ThreadList10SuspendAllEv", "_ZN3art11ClassLinker12VisitClassesEPNS_12ClassVisitorE", "_ZN3art11ClassLinker12VisitClassesEPFbPNS_6mirror5ClassEPvES4_", "_ZNK3art11ClassLinker17VisitClassLoadersEPNS_18ClassLoaderVisitorE", "_ZN3art6mirror6Object5CloneEPNS_6ThreadE", "_ZN3art6mirror6Object5CloneEPNS_6ThreadEm", "_ZN3art6mirror6Object5CloneEPNS_6ThreadEj", "_ZN3art22IndirectReferenceTable3AddEjPNS_6mirror6ObjectE", "_ZN3art22IndirectReferenceTable3AddENS_15IRTSegmentStateENS_6ObjPtrINS_6mirror6ObjectEEE", "_ZN3art2gc4Heap12VisitObjectsEPFvPNS_6mirror6ObjectEPvES5_", "_ZN3art2gc4Heap12GetInstancesERNS_24VariableSizedHandleScopeENS_6HandleINS_6mirror5ClassEEEiRNSt3__16vectorINS4_INS5_6ObjectEEENS8_9allocatorISB_EEEE", "_ZN3art2gc4Heap12GetInstancesERNS_24VariableSizedHandleScopeENS_6HandleINS_6mirror5ClassEEEbiRNSt3__16vectorINS4_INS5_6ObjectEEENS8_9allocatorISB_EEEE", "_ZN3art12StackVisitorC2EPNS_6ThreadEPNS_7ContextENS0_13StackWalkKindEjb", "_ZN3art12StackVisitorC2EPNS_6ThreadEPNS_7ContextENS0_13StackWalkKindEmb", "_ZN3art12StackVisitor9WalkStackILNS0_16CountTransitionsE0EEEvb", "_ZNK3art12StackVisitor9GetMethodEv", "_ZNK3art12StackVisitor16DescribeLocationEv", "_ZNK3art12StackVisitor24GetCurrentQuickFrameInfoEv", "_ZN3art7Context6CreateEv", "_ZN3art6Thread18GetLongJumpContextEv", "_ZN3art6mirror5Class13GetDescriptorEPNSt3__112basic_stringIcNS2_11char_traitsIcEENS2_9allocatorIcEEEE", "_ZN3art6mirror5Class11GetLocationEv", "_ZN3art9ArtMethod12PrettyMethodEb", "_ZN3art12PrettyMethodEPNS_9ArtMethodEb", "_ZN3art3Dbg13ConfigureJdwpERKNS_4JDWP11JdwpOptionsE", "_ZN3art31InternalDebuggerControlCallback13StartDebuggerEv", "_ZN3art3Dbg15gDebuggerActiveE", "_ZN3art15instrumentation15Instrumentation20EnableDeoptimizationEv", "_ZN3art15instrumentation15Instrumentation20DeoptimizeEverythingEPKc", "_ZN3art15instrumentation15Instrumentation20DeoptimizeEverythingEv", "_ZN3art7Runtime19DeoptimizeBootImageEv", "_ZN3art15instrumentation15Instrumentation10DeoptimizeEPNS_9ArtMethodE", "_ZN3art3Dbg9StartJdwpEv", "_ZN3art3Dbg8GoActiveEv", "_ZN3art3Dbg21RequestDeoptimizationERKNS_21DeoptimizationRequestE", "_ZN3art3Dbg20ManageDeoptimizationEv", "_ZN3art3Dbg9gRegistryE", "_ZN3art3jni12JniIdManager14DecodeMethodIdEP10_jmethodID", "_ZN3art3jni12JniIdManager13DecodeFieldIdEP9_jfieldID", "_ZN3art11interpreter18GetNterpEntryPointEv", "_ZN3art7Monitor17TranslateLocationEPNS_9ArtMethodEjPPKcPi"]) } : { functions: { _Z20dvmDecodeIndirectRefP6ThreadP8_jobject: ["dvmDecodeIndirectRef", "pointer", ["pointer", "pointer"]], _Z15dvmUseJNIBridgeP6MethodPv: ["dvmUseJNIBridge", "void", ["pointer", "pointer"]], _Z20dvmHeapSourceGetBasev: ["dvmHeapSourceGetBase", "pointer", []], _Z21dvmHeapSourceGetLimitv: ["dvmHeapSourceGetLimit", "pointer", []], _Z16dvmIsValidObjectPK6Object: ["dvmIsValidObject", "uint8", ["pointer"]], JNI_GetCreatedJavaVMs: ["JNI_GetCreatedJavaVMs", "int", ["pointer", "int", "pointer"]] }, variables: { gDvmJni: function(e3) {
        this.gDvmJni = e3;
      }, gDvm: function(e3) {
        this.gDvm = e3;
      } } }, { functions: s2 = {}, variables: l2 = {}, optionals: c2 = /* @__PURE__ */ new Set() } = a2, d2 = [];
      for (const [e3, t3] of Object.entries(s2)) {
        const n3 = i2.find(e3);
        null !== n3 ? "function" == typeof t3 ? t3.call(i2, n3) : i2[t3[0]] = new NativeFunction(n3, t3[1], t3[2], Ee) : c2.has(e3) || d2.push(e3);
      }
      for (const [e3, t3] of Object.entries(l2)) {
        const n3 = i2.find(e3);
        null !== n3 ? t3.call(i2, n3) : c2.has(e3) || d2.push(e3);
      }
      if (d2.length > 0) throw new Error("Java API only partially available; please file a bug. Missing: " + d2.join(", "));
      const u2 = Memory.alloc(X), h2 = Memory.alloc(4);
      if (o("JNI_GetCreatedJavaVMs", i2.JNI_GetCreatedJavaVMs(u2, 1, h2)), 0 === h2.readInt()) return null;
      if (i2.vm = u2.readPointer(), r2) {
        const e3 = be();
        let t3;
        t3 = e3 >= 27 ? 33554432 : e3 >= 24 ? 16777216 : 0, i2.kAccCompileDontBother = t3;
        const n3 = i2.vm.add(X).readPointer();
        i2.artRuntime = n3;
        const r3 = de(i2), o2 = r3.offset, a3 = o2.instrumentation;
        i2.artInstrumentation = null !== a3 ? n3.add(a3) : null;
        ye() >= 36e7 && null != i2.artInstrumentation && (i2.artInstrumentation = i2.artInstrumentation.readPointer()), i2.artHeap = n3.add(o2.heap).readPointer(), i2.artThreadList = n3.add(o2.threadList).readPointer();
        const s3 = n3.add(o2.classLinker).readPointer(), l3 = function(e4, t4) {
          const n4 = Ze(e4, t4);
          if (null === n4) throw new Error("Unable to determine ClassLinker field offsets");
          return n4;
        }(n3, r3).offset, c3 = s3.add(l3.quickResolutionTrampoline).readPointer(), d3 = s3.add(l3.quickImtConflictTrampoline).readPointer(), u3 = s3.add(l3.quickGenericJniTrampoline).readPointer(), h3 = s3.add(l3.quickToInterpreterBridgeTrampoline).readPointer();
        i2.artClassLinker = { address: s3, quickResolutionTrampoline: c3, quickImtConflictTrampoline: d3, quickGenericJniTrampoline: u3, quickToInterpreterBridgeTrampoline: h3 };
        const p3 = new Q(i2);
        i2.artQuickGenericJniTrampoline = Ke(u3, p3), i2.artQuickToInterpreterBridge = Ke(h3, p3), i2.artQuickResolutionTrampoline = Ke(c3, p3), void 0 === i2["art::JavaVMExt::AddGlobalRef"] && (i2["art::JavaVMExt::AddGlobalRef"] = function(e4) {
          const t4 = 4 === X ? { globalsLock: 32, globals: 72 } : { globalsLock: 64, globals: 112 }, n4 = e4.vm.add(t4.globalsLock), r4 = e4.vm.add(t4.globals), o3 = e4["art::IndirectReferenceTable::Add"], i3 = e4["art::ReaderWriterMutex::ExclusiveLock"], a4 = e4["art::ReaderWriterMutex::ExclusiveUnlock"], s4 = 0;
          return function(e5, t5, l4) {
            i3(n4, t5);
            try {
              return o3(r4, s4, l4);
            } finally {
              a4(n4, t5);
            }
          };
        }(i2)), void 0 === i2["art::JavaVMExt::DecodeGlobal"] && (i2["art::JavaVMExt::DecodeGlobal"] = function(e4) {
          const t4 = e4["art::Thread::DecodeJObject"];
          if (void 0 === t4) throw new Error("art::Thread::DecodeJObject is not available; please file a bug");
          return function(e5, n4, r4) {
            return t4(n4, r4);
          };
        }(i2)), void 0 === i2["art::ArtMethod::PrettyMethod"] && (i2["art::ArtMethod::PrettyMethod"] = i2["art::ArtMethod::PrettyMethodNullSafe"]), void 0 !== i2["art::interpreter::GetNterpEntryPoint"] ? i2.artNterpEntryPoint = i2["art::interpreter::GetNterpEntryPoint"]() : i2.artNterpEntryPoint = i2.find("ExecuteNterpImpl"), Ce = function(e4, t4) {
          const n4 = pe(t4).offset, r4 = fe().offset, o3 = `
#include <gum/guminterceptor.h>

extern GMutex lock;
extern GHashTable * methods;
extern GHashTable * replacements;
extern gpointer last_seen_art_method;

extern gpointer get_oat_quick_method_header_impl (gpointer method, gpointer pc);

void
init (void)
{
  g_mutex_init (&lock);
  methods = g_hash_table_new_full (NULL, NULL, NULL, NULL);
  replacements = g_hash_table_new_full (NULL, NULL, NULL, NULL);
}

void
finalize (void)
{
  g_hash_table_unref (replacements);
  g_hash_table_unref (methods);
  g_mutex_clear (&lock);
}

gboolean
is_replacement_method (gpointer method)
{
  gboolean is_replacement;

  g_mutex_lock (&lock);

  is_replacement = g_hash_table_contains (replacements, method);

  g_mutex_unlock (&lock);

  return is_replacement;
}

gpointer
get_replacement_method (gpointer original_method)
{
  gpointer replacement_method;

  g_mutex_lock (&lock);

  replacement_method = g_hash_table_lookup (methods, original_method);

  g_mutex_unlock (&lock);

  return replacement_method;
}

void
set_replacement_method (gpointer original_method,
                        gpointer replacement_method)
{
  g_mutex_lock (&lock);

  g_hash_table_insert (methods, original_method, replacement_method);
  g_hash_table_insert (replacements, replacement_method, original_method);

  g_mutex_unlock (&lock);
}

void
synchronize_replacement_methods (guint quick_code_offset,
                                 void * nterp_entrypoint,
                                 void * quick_to_interpreter_bridge)
{
  GHashTableIter iter;
  gpointer hooked_method, replacement_method;

  g_mutex_lock (&lock);

  g_hash_table_iter_init (&iter, methods);
  while (g_hash_table_iter_next (&iter, &hooked_method, &replacement_method))
  {
    void ** quick_code;

    *((uint32_t *) replacement_method) = *((uint32_t *) hooked_method);

    quick_code = hooked_method + quick_code_offset;
    if (*quick_code == nterp_entrypoint)
      *quick_code = quick_to_interpreter_bridge;
  }

  g_mutex_unlock (&lock);
}

void
delete_replacement_method (gpointer original_method)
{
  gpointer replacement_method;

  g_mutex_lock (&lock);

  replacement_method = g_hash_table_lookup (methods, original_method);
  if (replacement_method != NULL)
  {
    g_hash_table_remove (methods, original_method);
    g_hash_table_remove (replacements, replacement_method);
  }

  g_mutex_unlock (&lock);
}

gpointer
translate_method (gpointer method)
{
  gpointer translated_method;

  g_mutex_lock (&lock);

  translated_method = g_hash_table_lookup (replacements, method);

  g_mutex_unlock (&lock);

  return (translated_method != NULL) ? translated_method : method;
}

gpointer
find_replacement_method_from_quick_code (gpointer method,
                                         gpointer thread)
{
  gpointer replacement_method;
  gpointer managed_stack;
  gpointer top_quick_frame;
  gpointer link_managed_stack;
  gpointer * link_top_quick_frame;

  replacement_method = get_replacement_method (method);
  if (replacement_method == NULL)
    return NULL;

  /*
   * Stack check.
   *
   * Return NULL to indicate that the original method should be invoked, otherwise
   * return a pointer to the replacement ArtMethod.
   *
   * If the caller is our own JNI replacement stub, then a stack transition must
   * have been pushed onto the current thread's linked list.
   *
   * Therefore, we invoke the original method if the following conditions are met:
   *   1- The current managed stack is empty.
   *   2- The ArtMethod * inside the linked managed stack's top quick frame is the
   *      same as our replacement.
   */
  managed_stack = thread + ${n4.managedStack};
  top_quick_frame = *((gpointer *) (managed_stack + ${r4.topQuickFrame}));
  if (top_quick_frame != NULL)
    return replacement_method;

  link_managed_stack = *((gpointer *) (managed_stack + ${r4.link}));
  if (link_managed_stack == NULL)
    return replacement_method;

  link_top_quick_frame = GSIZE_TO_POINTER (*((gsize *) (link_managed_stack + ${r4.topQuickFrame})) & ~((gsize) 1));
  if (link_top_quick_frame == NULL || *link_top_quick_frame != replacement_method)
    return replacement_method;

  return NULL;
}

void
on_interpreter_do_call (GumInvocationContext * ic)
{
  gpointer method, replacement_method;

  method = gum_invocation_context_get_nth_argument (ic, 0);

  replacement_method = get_replacement_method (method);
  if (replacement_method != NULL)
    gum_invocation_context_replace_nth_argument (ic, 0, replacement_method);
}

gpointer
on_art_method_get_oat_quick_method_header (gpointer method,
                                           gpointer pc)
{
  if (is_replacement_method (method))
    return NULL;

  return get_oat_quick_method_header_impl (method, pc);
}

void
on_art_method_pretty_method (GumInvocationContext * ic)
{
  const guint this_arg_index = ${"arm64" === Process.arch ? 0 : 1};
  gpointer method;

  method = gum_invocation_context_get_nth_argument (ic, this_arg_index);
  if (method == NULL)
    gum_invocation_context_replace_nth_argument (ic, this_arg_index, last_seen_art_method);
  else
    last_seen_art_method = method;
}

void
on_leave_gc_concurrent_copying_copying_phase (GumInvocationContext * ic)
{
  GHashTableIter iter;
  gpointer hooked_method, replacement_method;

  g_mutex_lock (&lock);

  g_hash_table_iter_init (&iter, methods);
  while (g_hash_table_iter_next (&iter, &hooked_method, &replacement_method))
    *((uint32_t *) replacement_method) = *((uint32_t *) hooked_method);

  g_mutex_unlock (&lock);
}
`, i3 = 8, a4 = X, s4 = X, l4 = X, c4 = Memory.alloc(i3 + a4 + s4 + l4), d4 = c4.add(i3), u4 = d4.add(a4), h4 = u4.add(s4), p4 = e4.find(4 === X ? "_ZN3art9ArtMethod23GetOatQuickMethodHeaderEj" : "_ZN3art9ArtMethod23GetOatQuickMethodHeaderEm"), f3 = new CModule(o3, { lock: c4, methods: d4, replacements: u4, last_seen_art_method: h4, get_oat_quick_method_header_impl: p4 ?? ptr("0xdeadbeef") }), _2 = { exceptions: "propagate", scheduling: "exclusive" };
          return { handle: f3, replacedMethods: { isReplacement: new NativeFunction(f3.is_replacement_method, "bool", ["pointer"], _2), get: new NativeFunction(f3.get_replacement_method, "pointer", ["pointer"], _2), set: new NativeFunction(f3.set_replacement_method, "void", ["pointer", "pointer"], _2), synchronize: new NativeFunction(f3.synchronize_replacement_methods, "void", ["uint", "pointer", "pointer"], _2), delete: new NativeFunction(f3.delete_replacement_method, "void", ["pointer"], _2), translate: new NativeFunction(f3.translate_method, "pointer", ["pointer"], _2), findReplacementFromQuickCode: f3.find_replacement_method_from_quick_code }, getOatQuickMethodHeaderImpl: p4, hooks: { Interpreter: { doCall: f3.on_interpreter_do_call }, ArtMethod: { getOatQuickMethodHeader: f3.on_art_method_get_oat_quick_method_header, prettyMethod: f3.on_art_method_pretty_method }, Gc: { copyingPhase: { onLeave: f3.on_leave_gc_concurrent_copying_copying_phase }, runFlip: { onEnter: f3.on_leave_gc_concurrent_copying_copying_phase } } } };
        }(i2, p3), function(e4) {
          const t4 = e4["art::ArtMethod::PrettyMethod"];
          if (void 0 === t4) return;
          Interceptor.attach(t4.impl, Ce.hooks.ArtMethod.prettyMethod), Interceptor.flush();
        }(i2);
        let f2 = null;
        Object.defineProperty(i2, "jvmti", { get() {
          return null === f2 && (f2 = [De(p3, this.artRuntime)]), f2[0];
        } });
      }
      const p2 = t2.enumerateImports().filter((e3) => 0 === e3.name.indexOf("_Z")).reduce((e3, t3) => (e3[t3.name] = t3.address, e3), {});
      return i2.$new = new NativeFunction(p2._Znwm || p2._Znwj, "pointer", ["ulong"], Ee), i2.$delete = new NativeFunction(p2._ZdlPv, "void", ["pointer"], Ee), ke = r2 ? Pt : Tt, i2;
    }()), Ne;
  }
  function De(e2, t2) {
    let n2 = null;
    return e2.perform(() => {
      const r2 = Fe().find("_ZN3art7Runtime18EnsurePluginLoadedEPKcPNSt3__112basic_stringIcNS3_11char_traitsIcEENS3_9allocatorIcEEEE");
      if (null === r2) return;
      const o2 = new NativeFunction(r2, "bool", ["pointer", "pointer", "pointer"]), i2 = Memory.alloc(X);
      if (!o2(t2, Memory.allocUtf8String("libopenjdkjvmti.so"), i2)) return;
      const l2 = 1073741824 | a, c2 = e2.tryGetEnvHandle(l2);
      if (null === c2) return;
      n2 = new d(c2, e2);
      const u2 = Memory.alloc(8);
      u2.writeU64(s);
      0 !== n2.addCapabilities(u2) && (n2 = null);
    }), n2;
  }
  const ze = { ia32: Ve, x64: Ve, arm: function(e2) {
    if ("add.w" !== e2.mnemonic) return null;
    const t2 = e2.operands;
    if (3 !== t2.length) return null;
    const n2 = t2[2];
    if ("imm" !== n2.type) return null;
    return n2.value;
  }, arm64: function(e2) {
    if ("add" !== e2.mnemonic) return null;
    const t2 = e2.operands;
    if (3 !== t2.length) return null;
    if ("sp" === t2[0].value || "sp" === t2[1].value) return null;
    const n2 = t2[2];
    if ("imm" !== n2.type) return null;
    const r2 = n2.value.valueOf();
    if (r2 < 256 || r2 > 1024) return null;
    return r2;
  } };
  function Ve(e2) {
    if ("lea" !== e2.mnemonic) return null;
    const t2 = e2.operands[1].value.disp;
    return t2 < 256 || t2 > 1024 ? null : t2;
  }
  const $e = { ia32: Je, x64: Je, arm: function(e2) {
    return null;
  }, arm64: function(e2) {
    if ("ldr" !== e2.mnemonic) return null;
    const t2 = e2.operands;
    if ("x0" === t2[0].value) return null;
    const n2 = t2[1].value;
    if ("x0" !== n2.base) return null;
    const r2 = n2.disp;
    if (r2 < 256 || r2 > 1024) return null;
    return r2;
  } };
  function Je(e2) {
    if ("mov" !== e2.mnemonic) return null;
    const t2 = e2.operands;
    if ("rax" !== t2[0].value) return null;
    const n2 = t2[1];
    if ("mem" !== n2.type) return null;
    const r2 = n2.value;
    if ("rdi" !== r2.base) return null;
    const o2 = r2.disp;
    return o2 < 256 || o2 > 1024 ? null : o2;
  }
  const Be = { ia32: Ge, x64: Ge, arm: function(e2) {
    if ("ldr.w" === e2.mnemonic) return e2.operands[1].value.disp;
    return null;
  }, arm64: function(e2, t2) {
    if (null === t2) return null;
    const { mnemonic: n2 } = e2, { mnemonic: r2 } = t2;
    if ("cmp" === n2 && "ldr" === r2 || "bl" === n2 && "str" === r2) return t2.operands[1].value.disp;
    return null;
  } };
  function Ge(e2) {
    return "cmp" === e2.mnemonic ? e2.operands[0].value.disp : null;
  }
  function Ze(e2, t2) {
    if (null !== Le) return Le;
    const { classLinker: n2, internTable: r2 } = t2.offset, o2 = e2.add(n2).readPointer(), i2 = e2.add(r2).readPointer(), a2 = 4 === X ? 100 : 200, s2 = a2 + 100 * X, l2 = be();
    let c2 = null;
    for (let e3 = a2; e3 !== s2; e3 += X) {
      if (o2.add(e3).readPointer().equals(i2)) {
        let t3;
        t3 = l2 >= 30 || "R" === ge() ? 6 : l2 >= 29 ? 4 : l2 >= 23 ? 3 : 5;
        const n3 = e3 + t3 * X;
        let r3;
        r3 = l2 >= 23 ? n3 - 2 * X : n3 - 3 * X, c2 = { offset: { quickResolutionTrampoline: r3, quickImtConflictTrampoline: n3 - X, quickGenericJniTrampoline: n3, quickToInterpreterBridgeTrampoline: n3 + X } };
        break;
      }
    }
    return null !== c2 && (Le = c2), c2;
  }
  function He(e2) {
    let t2 = null;
    return e2.perform((n2) => {
      const r2 = qe(), o2 = he(e2), i2 = { artArrayLengthSize: 4, artArrayEntrySize: r2.size, artArrayMax: 50 }, a2 = { artArrayLengthSize: X, artArrayEntrySize: o2.size, artArrayMax: 100 }, s2 = (e3, t3, n3) => {
        const r3 = e3.add(t3).readPointer();
        if (r3.isNull()) return null;
        const o3 = 4 === n3 ? r3.readU32() : r3.readU64().valueOf();
        return o3 <= 0 ? null : { length: o3, data: r3.add(n3) };
      }, l2 = (e3, t3, n3, r3) => {
        try {
          const o3 = s2(e3, t3, r3.artArrayLengthSize);
          if (null === o3) return false;
          const i3 = Math.min(o3.length, r3.artArrayMax);
          for (let e4 = 0; e4 !== i3; e4++) {
            if (o3.data.add(e4 * r3.artArrayEntrySize).equals(n3)) return true;
          }
        } catch {
        }
        return false;
      }, c2 = n2.findClass("java/lang/Thread"), d2 = n2.newGlobalRef(c2);
      try {
        let r3;
        rt(e2, n2, (t3) => {
          r3 = Fe()["art::JavaVMExt::DecodeGlobal"](e2, t3, d2);
        });
        const o3 = Lt(n2.getFieldId(d2, "name", "Ljava/lang/String;")), c3 = Lt(n2.getStaticFieldId(d2, "MAX_PRIORITY", "I"));
        let u2 = -1, h2 = -1;
        for (let e3 = 0; 256 !== e3; e3 += 4) -1 === u2 && l2(r3, e3, c3, i2) && (u2 = e3), -1 === h2 && l2(r3, e3, o3, i2) && (h2 = e3);
        if (-1 === h2 || -1 === u2) throw new Error("Unable to find fields in java/lang/Thread; please file a bug");
        const p2 = h2 !== u2 ? u2 : 0, f2 = h2;
        let _2 = -1;
        const m2 = Nt(n2.getMethodId(d2, "getName", "()Ljava/lang/String;"));
        for (let e3 = 0; 256 !== e3; e3 += 4) -1 === _2 && l2(r3, e3, m2, a2) && (_2 = e3);
        if (-1 === _2) throw new Error("Unable to find methods in java/lang/Thread; please file a bug");
        let g2 = -1;
        const b2 = s2(r3, _2, a2.artArrayLengthSize).length;
        for (let e3 = _2; 256 !== e3; e3 += 4) if (r3.add(e3).readU16() === b2) {
          g2 = e3;
          break;
        }
        if (-1 === g2) throw new Error("Unable to find copied methods in java/lang/Thread; please file a bug");
        t2 = { offset: { ifields: f2, methods: _2, sfields: p2, copiedMethodsOffset: g2 } };
      } finally {
        n2.deleteLocalRef(c2), n2.deleteGlobalRef(d2);
      }
    }), t2;
  }
  function qe(e2) {
    const t2 = be();
    return t2 >= 23 ? { size: 16, offset: { accessFlags: 4 } } : t2 >= 21 ? { size: 24, offset: { accessFlags: 12 } } : null;
  }
  const We = { ia32: Qe, x64: Qe, arm: function(e2) {
    if ("ldr.w" === e2.mnemonic) return e2.operands[1].value.disp;
    return null;
  }, arm64: function(e2) {
    if ("ldr" === e2.mnemonic) return e2.operands[1].value.disp;
    return null;
  } };
  function Ke(e2, t2) {
    let n2;
    return t2.perform((t3) => {
      const r2 = Xe(t3), o2 = (0, We[Process.arch])(Instruction.parse(e2));
      n2 = null !== o2 ? r2.add(o2).readPointer() : e2;
    }), n2;
  }
  function Qe(e2) {
    return "jmp" === e2.mnemonic ? e2.operands[0].value.disp : null;
  }
  function Xe(e2) {
    return e2.handle.add(X).readPointer();
  }
  function Ye() {
    return 1e7 * be();
  }
  let et = null;
  const tt = 92;
  function nt(e2) {
    null === et && (et = new NativeFunction(Process.getModuleByName("libc.so").getExportByName("__system_property_get"), "int", ["pointer", "pointer"], Ee));
    const t2 = Memory.alloc(tt);
    return et(Memory.allocUtf8String(e2), t2), t2.readUtf8String();
  }
  function rt(e2, t2, n2) {
    const r2 = _e(e2, t2), o2 = Xe(t2).toString();
    if (Se[o2] = n2, r2(t2.handle), void 0 !== Se[o2]) throw delete Se[o2], new Error("Unable to perform state transition; please file a bug");
  }
  function ot(e2) {
    const t2 = e2.toString(), n2 = Se[t2];
    delete Se[t2], n2(e2);
  }
  function it(e2) {
    const t2 = Fe(), n2 = t2.artThreadList;
    t2["art::ThreadList::SuspendAll"](n2, Memory.allocUtf8String("frida"), 0);
    try {
      e2();
    } finally {
      t2["art::ThreadList::ResumeAll"](n2);
    }
  }
  class at {
    constructor(e2) {
      const t2 = Memory.alloc(4 * X), n2 = t2.add(X);
      t2.writePointer(n2);
      const r2 = new NativeCallback((t3, n3) => true === e2(n3) ? 1 : 0, "bool", ["pointer", "pointer"]);
      n2.add(2 * X).writePointer(r2), this.handle = t2, this._onVisit = r2;
    }
  }
  function st(e2) {
    return Fe()["art::ClassLinker::VisitClasses"] instanceof NativeFunction ? new at(e2) : new NativeCallback((t2) => true === e2(t2) ? 1 : 0, "bool", ["pointer", "pointer"]);
  }
  class lt {
    constructor(e2) {
      const t2 = Memory.alloc(4 * X), n2 = t2.add(X);
      t2.writePointer(n2);
      const r2 = new NativeCallback((t3, n3) => {
        e2(n3);
      }, "void", ["pointer", "pointer"]);
      n2.add(2 * X).writePointer(r2), this.handle = t2, this._onVisit = r2;
    }
  }
  function ct(e2) {
    return new lt(e2);
  }
  const dt = { "include-inlined-frames": 0, "skip-inlined-frames": 1 };
  class ut {
    constructor(e2) {
      this.handle = e2;
    }
    prettyMethod(e2 = true) {
      const t2 = new qt();
      return Fe()["art::ArtMethod::PrettyMethod"](t2, this.handle, e2 ? 1 : 0), t2.disposeToString();
    }
    toString() {
      return `ArtMethod(handle=${this.handle})`;
    }
  }
  const ht = { ia32: globalThis.X86Relocator, x64: globalThis.X86Relocator, arm: globalThis.ThumbRelocator, arm64: globalThis.Arm64Relocator }, pt = { ia32: globalThis.X86Writer, x64: globalThis.X86Writer, arm: globalThis.ThumbWriter, arm64: globalThis.Arm64Writer };
  function ft(e2, t2) {
    null === Re && (Re = Memory.alloc(Process.pageSize));
    const n2 = Re.add(Pe), r2 = Process.arch, o2 = pt[r2];
    return Memory.patchCode(n2, e2, (r3) => {
      const i2 = new o2(r3, { pc: n2 });
      if (t2(i2), i2.flush(), i2.offset > e2) throw new Error(`Wrote ${i2.offset}, exceeding maximum of ${e2}`);
    }), Pe += e2, "arm" === r2 ? n2.or(1) : n2;
  }
  function _t(e2, t2) {
    !function(e3) {
      if (xe) return;
      xe = true, function(e4) {
        const t3 = Fe(), n2 = [t3.artQuickGenericJniTrampoline, t3.artQuickToInterpreterBridge, t3.artQuickResolutionTrampoline];
        n2.forEach((t4) => {
          Memory.protect(t4, 32, "rwx");
          const n3 = new Rt(t4);
          n3.activate(e4), Ie.push(n3);
        });
      }(e3), function() {
        const e4 = Fe(), t3 = be(), { isApiLevel34OrApexEquivalent: n2 } = e4;
        let r2;
        if (t3 <= 22) r2 = /^_ZN3art11interpreter6DoCallILb[0-1]ELb[0-1]EEEbPNS_6mirror9ArtMethodEPNS_6ThreadERNS_11ShadowFrameEPKNS_11InstructionEtPNS_6JValueE$/;
        else if (t3 <= 33 && !n2) r2 = /^_ZN3art11interpreter6DoCallILb[0-1]ELb[0-1]EEEbPNS_9ArtMethodEPNS_6ThreadERNS_11ShadowFrameEPKNS_11InstructionEtPNS_6JValueE$/;
        else {
          if (!n2) throw new Error("Unable to find method invocation in ART; please file a bug");
          r2 = /^_ZN3art11interpreter6DoCallILb[0-1]EEEbPNS_9ArtMethodEPNS_6ThreadERNS_11ShadowFrameEPKNS_11InstructionEtbPNS_6JValueE$/;
        }
        const o2 = e4.module, i2 = [...o2.enumerateExports(), ...o2.enumerateSymbols()].filter((e5) => r2.test(e5.name));
        if (0 === i2.length) throw new Error("Unable to find method invocation in ART; please file a bug");
        for (const e5 of i2) Interceptor.attach(e5.address, Ce.hooks.Interpreter.doCall);
      }(), function() {
        const e4 = Fe(), t3 = e4.module, n2 = t3.findSymbolByName("_ZN3art2gc4Heap22CollectGarbageInternalENS0_9collector6GcTypeENS0_7GcCauseEbj");
        if (null === n2) return;
        const { artNterpEntryPoint: r2, artQuickToInterpreterBridge: o2 } = e4, i2 = he(e4.vm).offset.quickCode;
        Interceptor.attach(n2, { onLeave() {
          Ce.replacedMethods.synchronize(i2, r2, o2);
        } });
      }(), function() {
        const e4 = [["_ZN3art11ClassLinker26VisiblyInitializedCallback22MarkVisiblyInitializedEPNS_6ThreadE", "e90340f8 : ff0ff0ff"], ["_ZN3art11ClassLinker26VisiblyInitializedCallback29AdjustThreadVisibilityCounterEPNS_6ThreadEl", "7f0f00f9 : 1ffcffff"]], t3 = Fe(), n2 = t3.module;
        for (const [r2, o2] of e4) {
          const e5 = n2.findSymbolByName(r2);
          if (null === e5) continue;
          const i2 = Memory.scanSync(e5, 8192, o2);
          if (0 === i2.length) return;
          const { artNterpEntryPoint: a2, artQuickToInterpreterBridge: s2 } = t3, l2 = he(t3.vm).offset.quickCode;
          return void Interceptor.attach(i2[0].address, function() {
            Ce.replacedMethods.synchronize(l2, a2, s2);
          });
        }
      }();
    }(t2), function() {
      if (Ae) return;
      if (Ae = true, !function() {
        if (be() < 31) return false;
        const e4 = mt[Process.arch];
        if (void 0 === e4) return false;
        const t4 = e4.signatures.map(({ pattern: e5, offset: t5 = 0, validateMatch: n4 = yt }) => ({ pattern: new MatchPattern(e5.join("")), offset: t5, validateMatch: n4 })), n3 = [];
        for (const { base: e5, size: r3 } of Fe().module.enumerateRanges("--x")) for (const { pattern: o2, offset: i2, validateMatch: a2 } of t4) {
          const t5 = Memory.scanSync(e5, r3, o2).map(({ address: e6, size: t6 }) => ({ address: e6.sub(i2), size: t6 + i2 })).filter((e6) => {
            const t6 = a2(e6);
            return null !== t6 && (e6.validationResult = t6, true);
          });
          n3.push(...t5);
        }
        if (0 === n3.length) return false;
        return n3.forEach(e4.instrument), true;
      }()) {
        const { getOatQuickMethodHeaderImpl: e4 } = Ce;
        if (null === e4) return;
        try {
          Interceptor.replace(e4, Ce.hooks.ArtMethod.getOatQuickMethodHeader);
        } catch (e5) {
        }
      }
      const e3 = be();
      let t3 = null;
      const n2 = Fe();
      e3 > 28 ? t3 = n2.find("_ZN3art2gc9collector17ConcurrentCopying12CopyingPhaseEv") : e3 > 22 && (t3 = n2.find("_ZN3art2gc9collector17ConcurrentCopying12MarkingPhaseEv"));
      null !== t3 && Interceptor.attach(t3, Ce.hooks.Gc.copyingPhase);
      let r2 = null;
      r2 = n2.find("_ZN3art6Thread15RunFlipFunctionEPS0_"), null === r2 && (r2 = n2.find("_ZN3art6Thread15RunFlipFunctionEPS0_b"));
      null !== r2 && Interceptor.attach(r2, Ce.hooks.Gc.runFlip);
    }();
  }
  const mt = { arm: { signatures: [{ pattern: ["b0 68", "01 30", "0c d0", "1b 98", ":", "c0 ff", "c0 ff", "00 ff", "00 2f"], validateMatch: gt }, { pattern: ["d8 f8 08 00", "01 30", "0c d0", "1b 98", ":", "f0 ff ff 0f", "ff ff", "00 ff", "00 2f"], validateMatch: gt }, { pattern: ["b0 68", "01 30", "40 f0 c3 80", "00 25", ":", "c0 ff", "c0 ff", "c0 fb 00 d0", "ff f8"], validateMatch: gt }], instrument: function({ address: e2, size: t2, validationResult: n2 }) {
    const { methodReg: r2, target: o2 } = n2, i2 = Memory.alloc(Process.pageSize);
    let a2 = t2;
    Memory.patchCode(i2, 256, (t3) => {
      const n3 = new ThumbWriter(t3, { pc: i2 }), s2 = new ThumbRelocator(e2, n3);
      for (let e3 = 0; 2 !== e3; e3++) s2.readOne();
      s2.writeAll(), s2.readOne(), s2.skipOne(), n3.putBCondLabel("eq", "runtime_or_replacement_method");
      n3.putBytes([45, 237, 16, 10]);
      const l2 = ["r0", "r1", "r2", "r3"];
      n3.putPushRegs(l2), n3.putCallAddressWithArguments(Ce.replacedMethods.isReplacement, [r2]), n3.putCmpRegImm("r0", 0), n3.putPopRegs(l2);
      n3.putBytes([189, 236, 16, 10]), n3.putBCondLabel("ne", "runtime_or_replacement_method"), n3.putBLabel("regular_method"), s2.readOne();
      const c2 = s2.input.address.equals(o2.whenRegularMethod);
      for (n3.putLabel(c2 ? "regular_method" : "runtime_or_replacement_method"), s2.writeOne(); a2 < 10; ) {
        const e3 = s2.readOne();
        if (0 === e3) {
          a2 = 10;
          break;
        }
        a2 = e3;
      }
      s2.writeAll(), n3.putBranchAddress(e2.add(a2 + 1)), n3.putLabel(c2 ? "runtime_or_replacement_method" : "regular_method"), n3.putBranchAddress(o2.whenTrue), n3.flush();
    }), je.push(new vt(e2, a2, i2)), Memory.patchCode(e2, a2, (t3) => {
      const n3 = new ThumbWriter(t3, { pc: e2 });
      n3.putLdrRegAddress("pc", i2.or(1)), n3.flush();
    });
  } }, arm64: { signatures: [{ pattern: ["0a 40 b9", "1f 05 00 31", "40 01 00 54", "88 39 00 f0", ":", "fc ff ff", "1f fc ff ff", "1f 00 00 ff", "00 00 00 9f"], offset: 1, validateMatch: bt }, { pattern: ["0a 40 b9", "1f 05 00 31", "40 01 00 54", "00 0e 40 f9", ":", "fc ff ff", "1f fc ff ff", "1f 00 00 ff", "00 fc ff ff"], offset: 1, validateMatch: bt }, { pattern: ["0a 40 b9", "1f 05 00 31", "01 34 00 54", "e0 03 1f aa", ":", "fc ff ff", "1f fc ff ff", "1f 00 00 ff", "e0 ff ff ff"], offset: 1, validateMatch: bt }], instrument: function({ address: e2, size: t2, validationResult: n2 }) {
    const { methodReg: r2, scratchReg: o2, target: i2 } = n2, a2 = Memory.alloc(Process.pageSize);
    Memory.patchCode(a2, 256, (t3) => {
      const n3 = new Arm64Writer(t3, { pc: a2 }), o3 = new Arm64Relocator(e2, n3);
      for (let e3 = 0; 2 !== e3; e3++) o3.readOne();
      o3.writeAll(), o3.readOne(), o3.skipOne(), n3.putBCondLabel("eq", "runtime_or_replacement_method");
      const s2 = ["d0", "d1", "d2", "d3", "d4", "d5", "d6", "d7", "x0", "x1", "x2", "x3", "x4", "x5", "x6", "x7", "x8", "x9", "x10", "x11", "x12", "x13", "x14", "x15", "x16", "x17"], l2 = s2.length;
      for (let e3 = 0; e3 !== l2; e3 += 2) n3.putPushRegReg(s2[e3], s2[e3 + 1]);
      n3.putCallAddressWithArguments(Ce.replacedMethods.isReplacement, [r2]), n3.putCmpRegReg("x0", "xzr");
      for (let e3 = l2 - 2; e3 >= 0; e3 -= 2) n3.putPopRegReg(s2[e3], s2[e3 + 1]);
      n3.putBCondLabel("ne", "runtime_or_replacement_method"), n3.putBLabel("regular_method"), o3.readOne();
      const c2 = o3.input, d2 = c2.address.equals(i2.whenRegularMethod);
      n3.putLabel(d2 ? "regular_method" : "runtime_or_replacement_method"), o3.writeOne(), n3.putBranchAddress(c2.next), n3.putLabel(d2 ? "runtime_or_replacement_method" : "regular_method"), n3.putBranchAddress(i2.whenTrue), n3.flush();
    }), je.push(new vt(e2, t2, a2)), Memory.patchCode(e2, t2, (t3) => {
      const n3 = new Arm64Writer(t3, { pc: e2 });
      n3.putLdrRegAddress(o2, a2), n3.putBrReg(o2), n3.flush();
    });
  } } };
  function gt({ address: e2, size: t2 }) {
    const n2 = Instruction.parse(e2.or(1)), [r2, o2] = n2.operands, i2 = o2.value.base, a2 = r2.value, s2 = Instruction.parse(n2.next.add(2)), l2 = ptr(s2.operands[0].value), c2 = s2.address.add(s2.size);
    let d2, u2;
    return "beq" === s2.mnemonic ? (d2 = c2, u2 = l2) : (d2 = l2, u2 = c2), h(d2.or(1), function(e3) {
      const { mnemonic: t3 } = e3;
      if ("ldr" !== t3 && "ldr.w" !== t3) return null;
      const { base: n3, disp: r3 } = e3.operands[1].value;
      if (n3 !== i2 || 20 !== r3) return null;
      return { methodReg: i2, scratchReg: a2, target: { whenTrue: l2, whenRegularMethod: d2, whenRuntimeMethod: u2 } };
    }, { limit: 3 });
  }
  function bt({ address: e2, size: t2 }) {
    const [n2, r2] = Instruction.parse(e2).operands, o2 = r2.value.base, i2 = "x" + n2.value.substring(1), a2 = Instruction.parse(e2.add(8)), s2 = ptr(a2.operands[0].value), l2 = e2.add(12);
    let c2, d2;
    return "b.eq" === a2.mnemonic ? (c2 = l2, d2 = s2) : (c2 = s2, d2 = l2), h(c2, function(e3) {
      if ("ldr" !== e3.mnemonic) return null;
      const { base: t3, disp: n3 } = e3.operands[1].value;
      if (t3 !== o2 || 24 !== n3) return null;
      return { methodReg: o2, scratchReg: i2, target: { whenTrue: s2, whenRegularMethod: c2, whenRuntimeMethod: d2 } };
    }, { limit: 3 });
  }
  function yt() {
    return {};
  }
  class vt {
    constructor(e2, t2, n2) {
      this.address = e2, this.size = t2, this.originalCode = e2.readByteArray(t2), this.trampoline = n2;
    }
    revert() {
      Memory.patchCode(this.address, this.size, (e2) => {
        e2.writeByteArray(this.originalCode);
      });
    }
  }
  function wt(e2, t2 = {}) {
    const { limit: n2 = 16 } = t2, r2 = e2.getEnv();
    return null === Te && (Te = function(e3, t3) {
      const n3 = Fe(), r3 = Memory.alloc(Process.pointerSize), o2 = new CModule(`
#include <glib.h>
#include <stdbool.h>
#include <string.h>
#include <gum/gumtls.h>
#include <json-glib/json-glib.h>

typedef struct _ArtBacktrace ArtBacktrace;
typedef struct _ArtStackFrame ArtStackFrame;

typedef struct _ArtStackVisitor ArtStackVisitor;
typedef struct _ArtStackVisitorVTable ArtStackVisitorVTable;

typedef struct _ArtClass ArtClass;
typedef struct _ArtMethod ArtMethod;
typedef struct _ArtThread ArtThread;
typedef struct _ArtContext ArtContext;

typedef struct _JNIEnv JNIEnv;

typedef struct _StdString StdString;
typedef struct _StdTinyString StdTinyString;
typedef struct _StdLargeString StdLargeString;

typedef enum {
  STACK_WALK_INCLUDE_INLINED_FRAMES,
  STACK_WALK_SKIP_INLINED_FRAMES,
} StackWalkKind;

struct _StdTinyString
{
  guint8 unused;
  gchar data[(3 * sizeof (gpointer)) - 1];
};

struct _StdLargeString
{
  gsize capacity;
  gsize size;
  gchar * data;
};

struct _StdString
{
  union
  {
    guint8 flags;
    StdTinyString tiny;
    StdLargeString large;
  };
};

struct _ArtBacktrace
{
  GChecksum * id;
  GArray * frames;
  gchar * frames_json;
};

struct _ArtStackFrame
{
  ArtMethod * method;
  gsize dexpc;
  StdString description;
};

struct _ArtStackVisitorVTable
{
  void (* unused1) (void);
  void (* unused2) (void);
  bool (* visit) (ArtStackVisitor * visitor);
};

struct _ArtStackVisitor
{
  ArtStackVisitorVTable * vtable;

  guint8 padding[512];

  ArtStackVisitorVTable vtable_storage;

  ArtBacktrace * backtrace;
};

struct _ArtMethod
{
  guint32 declaring_class;
  guint32 access_flags;
};

extern GumTlsKey current_backtrace;

extern void (* perform_art_thread_state_transition) (JNIEnv * env);

extern ArtContext * art_make_context (ArtThread * thread);

extern void art_stack_visitor_init (ArtStackVisitor * visitor, ArtThread * thread, void * context, StackWalkKind walk_kind,
    size_t num_frames, bool check_suspended);
extern void art_stack_visitor_walk_stack (ArtStackVisitor * visitor, bool include_transitions);
extern ArtMethod * art_stack_visitor_get_method (ArtStackVisitor * visitor);
extern void art_stack_visitor_describe_location (StdString * description, ArtStackVisitor * visitor);
extern ArtMethod * translate_method (ArtMethod * method);
extern void translate_location (ArtMethod * method, guint32 pc, const gchar ** source_file, gint32 * line_number);
extern void get_class_location (StdString * result, ArtClass * klass);
extern void cxx_delete (void * mem);
extern unsigned long strtoul (const char * str, char ** endptr, int base);

static bool visit_frame (ArtStackVisitor * visitor);
static void art_stack_frame_destroy (ArtStackFrame * frame);

static void append_jni_type_name (GString * s, const gchar * name, gsize length);

static void std_string_destroy (StdString * str);
static gchar * std_string_get_data (StdString * str);

void
init (void)
{
  current_backtrace = gum_tls_key_new ();
}

void
finalize (void)
{
  gum_tls_key_free (current_backtrace);
}

ArtBacktrace *
_create (JNIEnv * env,
         guint limit)
{
  ArtBacktrace * bt;

  bt = g_new (ArtBacktrace, 1);
  bt->id = g_checksum_new (G_CHECKSUM_SHA1);
  bt->frames = (limit != 0)
      ? g_array_sized_new (FALSE, FALSE, sizeof (ArtStackFrame), limit)
      : g_array_new (FALSE, FALSE, sizeof (ArtStackFrame));
  g_array_set_clear_func (bt->frames, (GDestroyNotify) art_stack_frame_destroy);
  bt->frames_json = NULL;

  gum_tls_key_set_value (current_backtrace, bt);

  perform_art_thread_state_transition (env);

  gum_tls_key_set_value (current_backtrace, NULL);

  return bt;
}

void
_on_thread_state_transition_complete (ArtThread * thread)
{
  ArtContext * context;
  ArtStackVisitor visitor = {
    .vtable_storage = {
      .visit = visit_frame,
    },
  };

  context = art_make_context (thread);

  art_stack_visitor_init (&visitor, thread, context, STACK_WALK_SKIP_INLINED_FRAMES, 0, true);
  visitor.vtable = &visitor.vtable_storage;
  visitor.backtrace = gum_tls_key_get_value (current_backtrace);

  art_stack_visitor_walk_stack (&visitor, false);

  cxx_delete (context);
}

static bool
visit_frame (ArtStackVisitor * visitor)
{
  ArtBacktrace * bt = visitor->backtrace;
  ArtStackFrame frame;
  const gchar * description, * dexpc_part;

  frame.method = art_stack_visitor_get_method (visitor);

  art_stack_visitor_describe_location (&frame.description, visitor);

  description = std_string_get_data (&frame.description);
  if (strstr (description, " '<") != NULL)
    goto skip;

  dexpc_part = strstr (description, " at dex PC 0x");
  if (dexpc_part == NULL)
    goto skip;
  frame.dexpc = strtoul (dexpc_part + 13, NULL, 16);

  g_array_append_val (bt->frames, frame);

  g_checksum_update (bt->id, (guchar *) &frame.method, sizeof (frame.method));
  g_checksum_update (bt->id, (guchar *) &frame.dexpc, sizeof (frame.dexpc));

  return true;

skip:
  std_string_destroy (&frame.description);
  return true;
}

static void
art_stack_frame_destroy (ArtStackFrame * frame)
{
  std_string_destroy (&frame->description);
}

void
_destroy (ArtBacktrace * backtrace)
{
  g_free (backtrace->frames_json);
  g_array_free (backtrace->frames, TRUE);
  g_checksum_free (backtrace->id);
  g_free (backtrace);
}

const gchar *
_get_id (ArtBacktrace * backtrace)
{
  return g_checksum_get_string (backtrace->id);
}

const gchar *
_get_frames (ArtBacktrace * backtrace)
{
  GArray * frames = backtrace->frames;
  JsonBuilder * b;
  guint i;
  JsonNode * root;

  if (backtrace->frames_json != NULL)
    return backtrace->frames_json;

  b = json_builder_new_immutable ();

  json_builder_begin_array (b);

  for (i = 0; i != frames->len; i++)
  {
    ArtStackFrame * frame = &g_array_index (frames, ArtStackFrame, i);
    gchar * description, * ret_type, * paren_open, * paren_close, * arg_types, * token, * method_name, * class_name;
    GString * signature;
    gchar * cursor;
    ArtMethod * translated_method;
    StdString location;
    gsize dexpc;
    const gchar * source_file;
    gint32 line_number;

    description = std_string_get_data (&frame->description);

    ret_type = strchr (description, '\\'') + 1;

    paren_open = strchr (ret_type, '(');
    paren_close = strchr (paren_open, ')');
    *paren_open = '\\0';
    *paren_close = '\\0';

    arg_types = paren_open + 1;

    token = strrchr (ret_type, '.');
    *token = '\\0';

    method_name = token + 1;

    token = strrchr (ret_type, ' ');
    *token = '\\0';

    class_name = token + 1;

    signature = g_string_sized_new (128);

    append_jni_type_name (signature, class_name, method_name - class_name - 1);
    g_string_append_c (signature, ',');
    g_string_append (signature, method_name);
    g_string_append (signature, ",(");

    if (arg_types != paren_close)
    {
      for (cursor = arg_types; cursor != NULL;)
      {
        gsize length;
        gchar * next;

        token = strstr (cursor, ", ");
        if (token != NULL)
        {
          length = token - cursor;
          next = token + 2;
        }
        else
        {
          length = paren_close - cursor;
          next = NULL;
        }

        append_jni_type_name (signature, cursor, length);

        cursor = next;
      }
    }

    g_string_append_c (signature, ')');

    append_jni_type_name (signature, ret_type, class_name - ret_type - 1);

    translated_method = translate_method (frame->method);
    dexpc = (translated_method == frame->method) ? frame->dexpc : 0;

    get_class_location (&location, GSIZE_TO_POINTER (translated_method->declaring_class));

    translate_location (translated_method, dexpc, &source_file, &line_number);

    json_builder_begin_object (b);

    json_builder_set_member_name (b, "signature");
    json_builder_add_string_value (b, signature->str);

    json_builder_set_member_name (b, "origin");
    json_builder_add_string_value (b, std_string_get_data (&location));

    json_builder_set_member_name (b, "className");
    json_builder_add_string_value (b, class_name);

    json_builder_set_member_name (b, "methodName");
    json_builder_add_string_value (b, method_name);

    json_builder_set_member_name (b, "methodFlags");
    json_builder_add_int_value (b, translated_method->access_flags);

    json_builder_set_member_name (b, "fileName");
    json_builder_add_string_value (b, source_file);

    json_builder_set_member_name (b, "lineNumber");
    json_builder_add_int_value (b, line_number);

    json_builder_end_object (b);

    std_string_destroy (&location);
    g_string_free (signature, TRUE);
  }

  json_builder_end_array (b);

  root = json_builder_get_root (b);
  backtrace->frames_json = json_to_string (root, FALSE);
  json_node_unref (root);

  return backtrace->frames_json;
}

static void
append_jni_type_name (GString * s,
                      const gchar * name,
                      gsize length)
{
  gchar shorty = '\\0';
  gsize i;

  switch (name[0])
  {
    case 'b':
      if (strncmp (name, "boolean", length) == 0)
        shorty = 'Z';
      else if (strncmp (name, "byte", length) == 0)
        shorty = 'B';
      break;
    case 'c':
      if (strncmp (name, "char", length) == 0)
        shorty = 'C';
      break;
    case 'd':
      if (strncmp (name, "double", length) == 0)
        shorty = 'D';
      break;
    case 'f':
      if (strncmp (name, "float", length) == 0)
        shorty = 'F';
      break;
    case 'i':
      if (strncmp (name, "int", length) == 0)
        shorty = 'I';
      break;
    case 'l':
      if (strncmp (name, "long", length) == 0)
        shorty = 'J';
      break;
    case 's':
      if (strncmp (name, "short", length) == 0)
        shorty = 'S';
      break;
    case 'v':
      if (strncmp (name, "void", length) == 0)
        shorty = 'V';
      break;
  }

  if (shorty != '\\0')
  {
    g_string_append_c (s, shorty);

    return;
  }

  if (length > 2 && name[length - 2] == '[' && name[length - 1] == ']')
  {
    g_string_append_c (s, '[');
    append_jni_type_name (s, name, length - 2);

    return;
  }

  g_string_append_c (s, 'L');

  for (i = 0; i != length; i++)
  {
    gchar ch = name[i];
    if (ch != '.')
      g_string_append_c (s, ch);
    else
      g_string_append_c (s, '/');
  }

  g_string_append_c (s, ';');
}

static void
std_string_destroy (StdString * str)
{
  bool is_large = (str->flags & 1) != 0;
  if (is_large)
    cxx_delete (str->large.data);
}

static gchar *
std_string_get_data (StdString * str)
{
  bool is_large = (str->flags & 1) != 0;
  return is_large ? str->large.data : str->tiny.data;
}
`, { current_backtrace: Memory.alloc(Process.pointerSize), perform_art_thread_state_transition: r3, art_make_context: n3["art::Thread::GetLongJumpContext"] ?? n3["art::Context::Create"], art_stack_visitor_init: n3["art::StackVisitor::StackVisitor"], art_stack_visitor_walk_stack: n3["art::StackVisitor::WalkStack"], art_stack_visitor_get_method: n3["art::StackVisitor::GetMethod"], art_stack_visitor_describe_location: n3["art::StackVisitor::DescribeLocation"], translate_method: Ce.replacedMethods.translate, translate_location: n3["art::Monitor::TranslateLocation"], get_class_location: n3["art::mirror::Class::GetLocation"], cxx_delete: n3.$delete, strtoul: Process.getModuleByName("libc.so").getExportByName("strtoul") }), i2 = new NativeFunction(o2._create, "pointer", ["pointer", "uint"], Ee), a2 = new NativeFunction(o2._destroy, "void", ["pointer"], Ee), s2 = { exceptions: "propagate", scheduling: "exclusive" }, l2 = new NativeFunction(o2._get_id, "pointer", ["pointer"], s2), c2 = new NativeFunction(o2._get_frames, "pointer", ["pointer"], s2), d2 = Jt(e3, t3, o2._on_thread_state_transition_complete);
      function u2(e4) {
        a2(e4);
      }
      return o2._performData = d2, r3.writePointer(d2), o2.backtrace = (e4, t4) => {
        const n4 = i2(e4, t4), r4 = new Et(n4);
        return Script.bindWeak(r4, u2.bind(null, n4)), r4;
      }, o2.getId = (e4) => l2(e4).readUtf8String(), o2.getFrames = (e4) => JSON.parse(c2(e4).readUtf8String()), o2;
    }(e2, r2)), Te.backtrace(r2, n2);
  }
  class Et {
    constructor(e2) {
      this.handle = e2;
    }
    get id() {
      return Te.getId(this.handle);
    }
    get frames() {
      return Te.getFrames(this.handle);
    }
  }
  function St() {
    Me.forEach((e2) => {
      e2.vtablePtr.writePointer(e2.vtable), e2.vtableCountPtr.writeS32(e2.vtableCount);
    }), Me.clear();
    for (const e2 of Ie.splice(0)) e2.deactivate();
    for (const e2 of je.splice(0)) e2.revert();
  }
  function Nt(e2) {
    return kt(e2, "art::jni::JniIdManager::DecodeMethodId");
  }
  function Lt(e2) {
    return kt(e2, "art::jni::JniIdManager::DecodeFieldId");
  }
  function kt(e2, t2) {
    const n2 = Fe(), r2 = de(n2).offset, o2 = r2.jniIdManager, i2 = r2.jniIdsIndirection;
    if (null !== o2 && null !== i2) {
      const r3 = n2.artRuntime;
      if (0 !== r3.add(i2).readInt()) {
        const i3 = r3.add(o2).readPointer();
        return n2[t2](i3, e2);
      }
    }
    return e2;
  }
  const Ct = { ia32: function(e2, t2, n2, r2, o2) {
    const i2 = pe(o2).offset, a2 = he(o2).offset;
    let s2;
    return Memory.patchCode(e2, 128, (r3) => {
      const o3 = new X86Writer(r3, { pc: e2 }), l2 = new X86Relocator(t2, o3);
      o3.putPushax(), o3.putMovRegReg("ebp", "esp"), o3.putAndRegU32("esp", 4294967280), o3.putSubRegImm("esp", 512), o3.putBytes([15, 174, 4, 36]), o3.putMovRegFsU32Ptr("ebx", i2.self), o3.putCallAddressWithAlignedArguments(Ce.replacedMethods.findReplacementFromQuickCode, ["eax", "ebx"]), o3.putTestRegReg("eax", "eax"), o3.putJccShortLabel("je", "restore_registers", "no-hint"), o3.putMovRegOffsetPtrReg("ebp", 28, "eax"), o3.putLabel("restore_registers"), o3.putBytes([15, 174, 12, 36]), o3.putMovRegReg("esp", "ebp"), o3.putPopax(), o3.putJccShortLabel("jne", "invoke_replacement", "no-hint");
      do {
        s2 = l2.readOne();
      } while (s2 < n2 && !l2.eoi);
      l2.writeAll(), l2.eoi || o3.putJmpAddress(t2.add(s2)), o3.putLabel("invoke_replacement"), o3.putJmpRegOffsetPtr("eax", a2.quickCode), o3.flush();
    }), s2;
  }, x64: function(e2, t2, n2, r2, o2) {
    const i2 = pe(o2).offset, a2 = he(o2).offset;
    let s2;
    return Memory.patchCode(e2, 256, (r3) => {
      const o3 = new X86Writer(r3, { pc: e2 }), l2 = new X86Relocator(t2, o3);
      o3.putPushax(), o3.putMovRegReg("rbp", "rsp"), o3.putAndRegU32("rsp", 4294967280), o3.putSubRegImm("rsp", 512), o3.putBytes([15, 174, 4, 36]), o3.putMovRegGsU32Ptr("rbx", i2.self), o3.putCallAddressWithAlignedArguments(Ce.replacedMethods.findReplacementFromQuickCode, ["rdi", "rbx"]), o3.putTestRegReg("rax", "rax"), o3.putJccShortLabel("je", "restore_registers", "no-hint"), o3.putMovRegOffsetPtrReg("rbp", 64, "rax"), o3.putLabel("restore_registers"), o3.putBytes([15, 174, 12, 36]), o3.putMovRegReg("rsp", "rbp"), o3.putPopax(), o3.putJccShortLabel("jne", "invoke_replacement", "no-hint");
      do {
        s2 = l2.readOne();
      } while (s2 < n2 && !l2.eoi);
      l2.writeAll(), l2.eoi || o3.putJmpAddress(t2.add(s2)), o3.putLabel("invoke_replacement"), o3.putJmpRegOffsetPtr("rdi", a2.quickCode), o3.flush();
    }), s2;
  }, arm: function(e2, t2, n2, r2, o2) {
    const i2 = he(o2).offset, a2 = t2.and(oe);
    let s2;
    return Memory.patchCode(e2, 128, (r3) => {
      const o3 = new ThumbWriter(r3, { pc: e2 }), l2 = new ThumbRelocator(a2, o3);
      o3.putPushRegs(["r1", "r2", "r3", "r5", "r6", "r7", "r8", "r10", "r11", "lr"]), o3.putBytes([45, 237, 16, 10]), o3.putSubRegRegImm("sp", "sp", 8), o3.putStrRegRegOffset("r0", "sp", 0), o3.putCallAddressWithArguments(Ce.replacedMethods.findReplacementFromQuickCode, ["r0", "r9"]), o3.putCmpRegImm("r0", 0), o3.putBCondLabel("eq", "restore_registers"), o3.putStrRegRegOffset("r0", "sp", 0), o3.putLabel("restore_registers"), o3.putLdrRegRegOffset("r0", "sp", 0), o3.putAddRegRegImm("sp", "sp", 8), o3.putBytes([189, 236, 16, 10]), o3.putPopRegs(["lr", "r11", "r10", "r8", "r7", "r6", "r5", "r3", "r2", "r1"]), o3.putBCondLabel("ne", "invoke_replacement");
      do {
        s2 = l2.readOne();
      } while (s2 < n2 && !l2.eoi);
      l2.writeAll(), l2.eoi || o3.putLdrRegAddress("pc", t2.add(s2)), o3.putLabel("invoke_replacement"), o3.putLdrRegRegOffset("pc", "r0", i2.quickCode), o3.flush();
    }), s2;
  }, arm64: function(e2, t2, n2, { availableScratchRegs: r2 }, o2) {
    const i2 = he(o2).offset;
    let a2;
    return Memory.patchCode(e2, 256, (o3) => {
      const s2 = new Arm64Writer(o3, { pc: e2 }), l2 = new Arm64Relocator(t2, s2);
      s2.putPushRegReg("d0", "d1"), s2.putPushRegReg("d2", "d3"), s2.putPushRegReg("d4", "d5"), s2.putPushRegReg("d6", "d7"), s2.putPushRegReg("x1", "x2"), s2.putPushRegReg("x3", "x4"), s2.putPushRegReg("x5", "x6"), s2.putPushRegReg("x7", "x20"), s2.putPushRegReg("x21", "x22"), s2.putPushRegReg("x23", "x24"), s2.putPushRegReg("x25", "x26"), s2.putPushRegReg("x27", "x28"), s2.putPushRegReg("x29", "lr"), s2.putSubRegRegImm("sp", "sp", 16), s2.putStrRegRegOffset("x0", "sp", 0), s2.putCallAddressWithArguments(Ce.replacedMethods.findReplacementFromQuickCode, ["x0", "x19"]), s2.putCmpRegReg("x0", "xzr"), s2.putBCondLabel("eq", "restore_registers"), s2.putStrRegRegOffset("x0", "sp", 0), s2.putLabel("restore_registers"), s2.putLdrRegRegOffset("x0", "sp", 0), s2.putAddRegRegImm("sp", "sp", 16), s2.putPopRegReg("x29", "lr"), s2.putPopRegReg("x27", "x28"), s2.putPopRegReg("x25", "x26"), s2.putPopRegReg("x23", "x24"), s2.putPopRegReg("x21", "x22"), s2.putPopRegReg("x7", "x20"), s2.putPopRegReg("x5", "x6"), s2.putPopRegReg("x3", "x4"), s2.putPopRegReg("x1", "x2"), s2.putPopRegReg("d6", "d7"), s2.putPopRegReg("d4", "d5"), s2.putPopRegReg("d2", "d3"), s2.putPopRegReg("d0", "d1"), s2.putBCondLabel("ne", "invoke_replacement");
      do {
        a2 = l2.readOne();
      } while (a2 < n2 && !l2.eoi);
      if (l2.writeAll(), !l2.eoi) {
        const e3 = Array.from(r2)[0];
        s2.putLdrRegAddress(e3, t2.add(a2)), s2.putBrReg(e3);
      }
      s2.putLabel("invoke_replacement"), s2.putLdrRegRegOffset("x16", "x0", i2.quickCode), s2.putBrReg("x16"), s2.flush();
    }), a2;
  } };
  const jt = { ia32: Mt, x64: Mt, arm: function(e2, t2, n2) {
    const r2 = e2.and(oe);
    Memory.patchCode(r2, 16, (e3) => {
      const n3 = new ThumbWriter(e3, { pc: r2 });
      n3.putLdrRegAddress("pc", t2.or(1)), n3.flush();
    });
  }, arm64: function(e2, t2, n2) {
    Memory.patchCode(e2, 16, (r2) => {
      const o2 = new Arm64Writer(r2, { pc: e2 });
      16 === n2 ? o2.putLdrRegAddress("x16", t2) : o2.putAdrpRegAddress("x16", t2), o2.putBrReg("x16"), o2.flush();
    });
  } };
  function Mt(e2, t2, n2) {
    Memory.patchCode(e2, 16, (n3) => {
      const r2 = new X86Writer(n3, { pc: e2 });
      r2.putJmpAddress(t2), r2.flush();
    });
  }
  const It = { ia32: 5, x64: 16, arm: 8, arm64: 16 };
  class Rt {
    constructor(e2) {
      this.quickCode = e2, this.quickCodeAddress = "arm" === Process.arch ? e2.and(oe) : e2, this.redirectSize = 0, this.trampoline = null, this.overwrittenPrologue = null, this.overwrittenPrologueLength = 0;
    }
    _canRelocateCode(e2, t2) {
      const n2 = pt[Process.arch], r2 = ht[Process.arch], { quickCodeAddress: o2 } = this, i2 = new r2(o2, new n2(o2));
      let a2;
      if ("arm64" === Process.arch) {
        let n3 = /* @__PURE__ */ new Set(["x16", "x17"]);
        do {
          const e3 = i2.readOne(), t3 = new Set(n3), { read: r3, written: o3 } = i2.input.regsAccessed;
          for (const e4 of [r3, o3]) for (const n4 of e4) {
            let e5;
            e5 = n4.startsWith("w") ? "x" + n4.substring(1) : n4, t3.delete(e5);
          }
          if (0 === t3.size) break;
          a2 = e3, n3 = t3;
        } while (a2 < e2 && !i2.eoi);
        t2.availableScratchRegs = n3;
      } else do {
        a2 = i2.readOne();
      } while (a2 < e2 && !i2.eoi);
      return a2 >= e2;
    }
    _allocateTrampoline() {
      if (null === Oe) {
        Oe = new n(4 === X ? 128 : 256);
      }
      const e2 = It[Process.arch];
      let t2, r2, o2 = 1;
      const i2 = {};
      if (4 === X || this._canRelocateCode(e2, i2)) t2 = e2, r2 = {};
      else {
        let e3;
        "x64" === Process.arch ? (t2 = 5, e3 = 2147467263) : "arm64" === Process.arch && (t2 = 8, e3 = 4294963200, o2 = 4096), r2 = { near: this.quickCodeAddress, maxDistance: e3 };
      }
      return this.redirectSize = t2, this.trampoline = Oe.allocateSlice(r2, o2), i2;
    }
    _destroyTrampoline() {
      Oe.freeSlice(this.trampoline);
    }
    activate(e2) {
      const t2 = this._allocateTrampoline(), { trampoline: n2, quickCode: r2, redirectSize: o2 } = this, i2 = (0, Ct[Process.arch])(n2, r2, o2, t2, e2);
      this.overwrittenPrologueLength = i2, this.overwrittenPrologue = Memory.dup(this.quickCodeAddress, i2);
      (0, jt[Process.arch])(r2, n2, o2);
    }
    deactivate() {
      const { quickCodeAddress: e2, overwrittenPrologueLength: t2 } = this, n2 = pt[Process.arch];
      Memory.patchCode(e2, t2, (r2) => {
        const o2 = new n2(r2, { pc: e2 }), { overwrittenPrologue: i2 } = this;
        o2.putBytes(i2.readByteArray(t2)), o2.flush();
      }), this._destroyTrampoline();
    }
  }
  class Pt {
    constructor(e2) {
      const t2 = Nt(e2);
      this.methodId = t2, this.originalMethod = null, this.hookedMethodId = t2, this.replacementMethodId = null, this.interceptor = null;
    }
    replace(e2, t2, n2, r2, o2) {
      const { kAccCompileDontBother: i2, artNterpEntryPoint: a2 } = o2;
      this.originalMethod = At(this.methodId, r2);
      const s2 = this.originalMethod.accessFlags;
      if (268435456 & s2 && be() < 28) {
        const e3 = this.originalMethod.jniCode;
        this.hookedMethodId = e3.add(2 * X).readPointer(), this.originalMethod = At(this.hookedMethodId, r2);
      }
      const { hookedMethodId: l2 } = this, c2 = function(e3, t3) {
        const n3 = Fe();
        if (be() < 23) {
          const t4 = n3["art::Thread::CurrentFromGdb"]();
          return n3["art::mirror::Object::Clone"](e3, t4);
        }
        return Memory.dup(e3, he(t3).size);
      }(l2, r2);
      this.replacementMethodId = c2, xt(c2, { jniCode: e2, accessFlags: (-3670017 & s2 | re | i2) >>> 0, quickCode: o2.artClassLinker.quickGenericJniTrampoline, interpreterCode: o2.artInterpreterToCompiledCodeBridge }, r2);
      let d2 = 1209008128;
      0 === (s2 & re) && (d2 |= 524288), xt(l2, { accessFlags: (s2 & ~d2 | i2) >>> 0 }, r2);
      const u2 = this.originalMethod.quickCode;
      if (null !== a2 && u2.equals(a2) && xt(l2, { quickCode: o2.artQuickToInterpreterBridge }, r2), !function(e3) {
        const t3 = Fe(), { module: n3, artClassLinker: r3 } = t3;
        return e3.equals(r3.quickGenericJniTrampoline) || e3.equals(r3.quickToInterpreterBridgeTrampoline) || e3.equals(r3.quickResolutionTrampoline) || e3.equals(r3.quickImtConflictTrampoline) || e3.compare(n3.base) >= 0 && e3.compare(n3.base.add(n3.size)) < 0;
      }(u2)) {
        const e3 = new Rt(u2);
        e3.activate(r2), this.interceptor = e3;
      }
      Ce.replacedMethods.set(l2, c2), _t(0, r2);
    }
    revert(e2) {
      const { hookedMethodId: t2, interceptor: n2 } = this;
      xt(t2, this.originalMethod, e2), Ce.replacedMethods.delete(t2), null !== n2 && (n2.deactivate(), this.interceptor = null);
    }
    resolveTarget(e2, t2, n2, r2) {
      return this.hookedMethodId;
    }
  }
  function At(e2, t2) {
    const n2 = he(t2).offset;
    return ["jniCode", "accessFlags", "quickCode", "interpreterCode"].reduce((t3, r2) => {
      const o2 = n2[r2];
      if (void 0 === o2) return t3;
      const i2 = e2.add(o2), a2 = "accessFlags" === r2 ? Y : ee;
      return t3[r2] = a2.call(i2), t3;
    }, {});
  }
  function xt(e2, t2, n2) {
    const r2 = he(n2).offset;
    Object.keys(t2).forEach((n3) => {
      const o2 = r2[n3];
      if (void 0 === o2) return;
      const i2 = e2.add(o2);
      ("accessFlags" === n3 ? te : ne).call(i2, t2[n3]);
    });
  }
  class Tt {
    constructor(e2) {
      this.methodId = e2, this.originalMethod = null;
    }
    replace(e2, t2, n2, r2, o2) {
      const { methodId: i2 } = this;
      this.originalMethod = Memory.dup(i2, 56);
      let a2 = n2.reduce((e3, t3) => e3 + t3.size, 0);
      t2 && a2++;
      const s2 = (i2.add(4).readU32() | re) >>> 0, l2 = a2, c2 = a2;
      i2.add(4).writeU32(s2), i2.add(10).writeU16(l2), i2.add(12).writeU16(0), i2.add(14).writeU16(c2), i2.add(36).writeU32(function(e3) {
        if ("ia32" !== Process.arch) return se;
        const t3 = e3.add(28).readPointer().readCString();
        if (null === t3 || 0 === t3.length || t3.length > 65535) return se;
        let n3;
        switch (t3[0]) {
          case "V":
            n3 = 0;
            break;
          case "F":
            n3 = 1;
            break;
          case "D":
            n3 = 2;
            break;
          case "J":
            n3 = 3;
            break;
          case "Z":
          case "B":
            n3 = 7;
            break;
          case "C":
            n3 = 6;
            break;
          case "S":
            n3 = 5;
            break;
          default:
            n3 = 4;
        }
        let r3 = 0;
        for (let e4 = t3.length - 1; e4 > 0; e4--) {
          const n4 = t3[e4];
          r3 += "D" === n4 || "J" === n4 ? 2 : 1;
        }
        return n3 << 28 | r3;
      }(i2)), o2.dvmUseJNIBridge(i2, e2);
    }
    revert(e2) {
      Memory.copy(this.methodId, this.originalMethod, 56);
    }
    resolveTarget(e2, t2, n2, r2) {
      const o2 = n2.handle.add(12).readPointer();
      let i2, a2;
      if (t2) i2 = r2.dvmDecodeIndirectRef(o2, e2.$h);
      else {
        const t3 = e2.$borrowClassHandle(n2);
        i2 = r2.dvmDecodeIndirectRef(o2, t3.value), t3.unref(n2);
      }
      a2 = t2 ? i2.add(0).readPointer() : i2;
      const s2 = a2.toString(16);
      let l2 = Me.get(s2);
      if (void 0 === l2) {
        const e3 = a2.add(116), t3 = a2.add(112), n3 = e3.readPointer(), r3 = t3.readS32(), o3 = r3 * X, i3 = Memory.alloc(2 * o3);
        Memory.copy(i3, n3, o3), e3.writePointer(i3), l2 = { classObject: a2, vtablePtr: e3, vtableCountPtr: t3, vtable: n3, vtableCount: r3, shadowVtable: i3, shadowVtableCount: r3, targetMethods: /* @__PURE__ */ new Map() }, Me.set(s2, l2);
      }
      const c2 = this.methodId.toString(16);
      let d2 = l2.targetMethods.get(c2);
      if (void 0 === d2) {
        d2 = Memory.dup(this.originalMethod, 56);
        const e3 = l2.shadowVtableCount++;
        l2.shadowVtable.add(e3 * X).writePointer(d2), d2.add(8).writeU16(e3), l2.vtableCountPtr.writeS32(l2.shadowVtableCount), l2.targetMethods.set(c2, d2);
      }
      return d2;
    }
  }
  function Ut(e2, t2, n2) {
    Dt(e2, t2, 5, n2);
  }
  function Ot(e2, t2) {
    Dt(e2, t2, 3);
  }
  function Ft(e2, t2) {
    const n2 = Fe();
    if (be() < 26) throw new Error("This API is only available on Android >= 8.0");
    rt(e2, t2, (e3) => {
      n2["art::Runtime::DeoptimizeBootImage"](n2.artRuntime);
    });
  }
  function Dt(e2, t2, n2, r2) {
    const o2 = Fe();
    if (be() < 24) throw new Error("This API is only available on Android >= 7.0");
    rt(e2, t2, (e3) => {
      if (be() < 30) {
        o2.isJdwpStarted() || function(e5) {
          const t3 = new zt();
          e5["art::Dbg::SetJdwpAllowed"](1);
          const n3 = function() {
            const e6 = be() < 28 ? 2 : 3, t4 = e6, n4 = 0, r4 = 8 + le + 2, o3 = Memory.alloc(r4);
            return o3.writeU32(t4).add(4).writeU8(1).add(1).writeU8(0).add(1).add(le).writeU16(n4), o3;
          }();
          e5["art::Dbg::ConfigureJdwp"](n3);
          const r3 = e5["art::InternalDebuggerControlCallback::StartDebugger"];
          void 0 !== r3 ? r3(NULL) : e5["art::Dbg::StartJdwp"]();
        }(o2), o2.isDebuggerActive() || o2["art::Dbg::GoActive"]();
        const e4 = Memory.alloc(8 + X);
        switch (e4.writeU32(n2), n2) {
          case 3:
            break;
          case 5:
            e4.add(8).writePointer(r2);
            break;
          default:
            throw new Error("Unsupported deoptimization kind");
        }
        o2["art::Dbg::RequestDeoptimization"](e4), o2["art::Dbg::ManageDeoptimization"]();
      } else {
        const e4 = o2.artInstrumentation;
        if (null === e4) throw new Error("Unable to find Instrumentation class in ART; please file a bug");
        const t3 = o2["art::Instrumentation::EnableDeoptimization"];
        if (void 0 !== t3) {
          !!e4.add(ue().offset.deoptimizationEnabled).readU8() || t3(e4);
        }
        switch (n2) {
          case 3:
            o2["art::Instrumentation::DeoptimizeEverything"](e4, Memory.allocUtf8String("frida"));
            break;
          case 5:
            o2["art::Instrumentation::Deoptimize"](e4, r2);
            break;
          default:
            throw new Error("Unsupported deoptimization kind");
        }
      }
    });
  }
  class zt {
    constructor() {
      const e2 = Process.getModuleByName("libart.so"), t2 = e2.getExportByName("_ZN3art4JDWP12JdwpAdbState6AcceptEv"), n2 = e2.getExportByName("_ZN3art4JDWP12JdwpAdbState15ReceiveClientFdEv"), r2 = Vt(), o2 = Vt();
      this._controlFd = r2[0], this._clientFd = o2[0];
      let i2 = null;
      i2 = Interceptor.attach(t2, function(e3) {
        const t3 = e3[0];
        Memory.scanSync(t3.add(8252), 256, "00 ff ff ff ff 00")[0].address.add(1).writeS32(r2[1]), i2.detach();
      }), Interceptor.replace(n2, new NativeCallback(function(e3) {
        return Interceptor.revert(n2), o2[1];
      }, "int", ["pointer"])), Interceptor.flush(), this._handshakeRequest = this._performHandshake();
    }
    async _performHandshake() {
      const e2 = new UnixInputStream(this._clientFd, { autoClose: false }), t2 = new UnixOutputStream(this._clientFd, { autoClose: false }), n2 = [74, 68, 87, 80, 45, 72, 97, 110, 100, 115, 104, 97, 107, 101];
      try {
        await t2.writeAll(n2), await e2.readAll(n2.length);
      } catch (e3) {
      }
    }
  }
  function Vt() {
    null === Ue && (Ue = new NativeFunction(Process.getModuleByName("libc.so").getExportByName("socketpair"), "int", ["int", "int", "int", "pointer"]));
    const e2 = Memory.alloc(8);
    if (-1 === Ue(1, 1, 0, e2)) throw new Error("Unable to create socketpair for JDWP");
    return [e2.readS32(), e2.add(4).readS32()];
  }
  const $t = { ia32: Bt, x64: Bt, arm: function(e2, t2, n2, r2, o2, i2, a2) {
    const s2 = {}, l2 = /* @__PURE__ */ new Set(), c2 = ptr(1).not(), d2 = [n2];
    for (; d2.length > 0; ) {
      let e3 = d2.shift();
      const t3 = Object.values(s2).some(({ begin: t4, end: n4 }) => e3.compare(t4) >= 0 && e3.compare(n4) < 0);
      if (t3) continue;
      const n3 = e3.and(c2), o3 = n3.toString(), i3 = e3.and(1);
      let a3 = { begin: n3 }, u3 = null, h3 = false, p3 = 0;
      do {
        if (e3.equals(r2)) {
          h3 = true;
          break;
        }
        const t4 = Instruction.parse(e3), { mnemonic: n4 } = t4;
        u3 = t4;
        const f3 = e3.and(c2).toString(), _3 = s2[f3];
        if (void 0 !== _3) {
          delete s2[_3.begin.toString()], s2[o3] = _3, _3.begin = a3.begin, a3 = null;
          break;
        }
        const m3 = 0 === p3;
        let g2 = null;
        switch (n4) {
          case "b":
            g2 = ptr(t4.operands[0].value), h3 = m3;
            break;
          case "beq.w":
          case "beq":
          case "bne":
          case "bne.w":
          case "bgt":
            g2 = ptr(t4.operands[0].value);
            break;
          case "cbz":
          case "cbnz":
            g2 = ptr(t4.operands[1].value);
            break;
          case "pop.w":
            m3 && (h3 = 1 === t4.operands.filter((e4) => "pc" === e4.value).length);
        }
        switch (n4) {
          case "it":
            p3 = 1;
            break;
          case "itt":
            p3 = 2;
            break;
          case "ittt":
            p3 = 3;
            break;
          case "itttt":
            p3 = 4;
            break;
          default:
            p3 > 0 && p3--;
        }
        null !== g2 && (l2.add(g2.toString()), d2.push(g2.or(i3)), d2.sort((e4, t5) => e4.compare(t5))), e3 = t4.next;
      } while (!h3);
      null !== a3 && (a3.end = u3.address.add(u3.size), s2[o3] = a3);
    }
    const u2 = Object.keys(s2).map((e3) => s2[e3]);
    u2.sort((e3, t3) => e3.begin.compare(t3.begin));
    const h2 = s2[n2.and(c2).toString()];
    u2.splice(u2.indexOf(h2), 1), u2.unshift(h2);
    const p2 = new ThumbWriter(e2, { pc: t2 });
    let f2 = false, _2 = null, m2 = null;
    u2.forEach((e3) => {
      const t3 = new ThumbRelocator(e3.begin, p2);
      let n3 = e3.begin;
      const r3 = e3.end;
      let s3 = 0;
      do {
        if (0 === t3.readOne()) throw new Error("Unexpected end of block");
        const e4 = t3.input;
        n3 = e4.address, s3 = e4.size;
        const { mnemonic: r4 } = e4, c3 = n3.toString();
        l2.has(c3) && p2.putLabel(c3);
        let d3 = true;
        switch (r4) {
          case "b":
            p2.putBLabel(Zt(e4.operands[0])), d3 = false;
            break;
          case "beq.w":
            p2.putBCondLabelWide("eq", Zt(e4.operands[0])), d3 = false;
            break;
          case "bne.w":
            p2.putBCondLabelWide("ne", Zt(e4.operands[0])), d3 = false;
            break;
          case "beq":
          case "bne":
          case "bgt":
            p2.putBCondLabelWide(r4.substr(1), Zt(e4.operands[0])), d3 = false;
            break;
          case "cbz": {
            const t4 = e4.operands;
            p2.putCbzRegLabel(t4[0].value, Zt(t4[1])), d3 = false;
            break;
          }
          case "cbnz": {
            const t4 = e4.operands;
            p2.putCbnzRegLabel(t4[0].value, Zt(t4[1])), d3 = false;
            break;
          }
          case "str":
          case "str.w": {
            const t4 = e4.operands[1].value, n4 = t4.disp;
            if (n4 === o2) {
              _2 = t4.base;
              const e5 = "r4" !== _2 ? "r4" : "r5", n5 = ["r0", "r1", "r2", "r3", e5, "r9", "r12", "lr"];
              p2.putPushRegs(n5), p2.putMrsRegReg(e5, "apsr-nzcvq"), p2.putCallAddressWithArguments(a2, [_2]), p2.putMsrRegReg("apsr-nzcvq", e5), p2.putPopRegs(n5), f2 = true, d3 = false;
            } else i2.has(n4) && t4.base === _2 && (d3 = false);
            break;
          }
          case "ldr": {
            const [t4, n4] = e4.operands;
            if ("mem" === n4.type) {
              const e5 = n4.value;
              "r" === e5.base[0] && e5.disp === ie && (m2 = t4.value);
            }
            break;
          }
          case "blx":
            e4.operands[0].value === m2 && (p2.putLdrRegRegOffset("r0", "r0", 4), p2.putCallAddressWithArguments(a2, ["r0"]), f2 = true, m2 = null, d3 = false);
        }
        d3 ? t3.writeAll() : t3.skipOne();
      } while (!n3.add(s3).equals(r3));
      t3.dispose();
    }), p2.dispose(), f2 || Gt();
    return new NativeFunction(t2.or(1), "void", ["pointer"], Ee);
  }, arm64: function(e2, t2, n2, r2, o2, i2, a2) {
    const s2 = {}, l2 = /* @__PURE__ */ new Set(), c2 = [n2];
    for (; c2.length > 0; ) {
      let e3 = c2.shift();
      if (Object.values(s2).some(({ begin: t4, end: n4 }) => e3.compare(t4) >= 0 && e3.compare(n4) < 0)) continue;
      const t3 = e3.toString();
      let n3 = { begin: e3 }, o3 = null, i3 = false;
      do {
        if (e3.equals(r2)) {
          i3 = true;
          break;
        }
        let a3;
        try {
          a3 = Instruction.parse(e3);
        } catch (t4) {
          if (0 === e3.readU32()) {
            i3 = true;
            break;
          }
          throw t4;
        }
        o3 = a3;
        const d3 = s2[a3.address.toString()];
        if (void 0 !== d3) {
          delete s2[d3.begin.toString()], s2[t3] = d3, d3.begin = n3.begin, n3 = null;
          break;
        }
        let u3 = null;
        switch (a3.mnemonic) {
          case "b":
            u3 = ptr(a3.operands[0].value), i3 = true;
            break;
          case "b.eq":
          case "b.ne":
          case "b.le":
          case "b.gt":
            u3 = ptr(a3.operands[0].value);
            break;
          case "cbz":
          case "cbnz":
            u3 = ptr(a3.operands[1].value);
            break;
          case "tbz":
          case "tbnz":
            u3 = ptr(a3.operands[2].value);
            break;
          case "ret":
            i3 = true;
        }
        null !== u3 && (l2.add(u3.toString()), c2.push(u3), c2.sort((e4, t4) => e4.compare(t4))), e3 = a3.next;
      } while (!i3);
      null !== n3 && (n3.end = o3.address.add(o3.size), s2[t3] = n3);
    }
    const d2 = Object.keys(s2).map((e3) => s2[e3]);
    d2.sort((e3, t3) => e3.begin.compare(t3.begin));
    const u2 = s2[n2.toString()];
    d2.splice(d2.indexOf(u2), 1), d2.unshift(u2);
    const h2 = new Arm64Writer(e2, { pc: t2 });
    h2.putBLabel("performTransition");
    const p2 = t2.add(h2.offset);
    h2.putPushAllXRegisters(), h2.putCallAddressWithArguments(a2, ["x0"]), h2.putPopAllXRegisters(), h2.putRet(), h2.putLabel("performTransition");
    let f2 = false, _2 = null, m2 = null;
    d2.forEach((e3) => {
      const t3 = e3.end.sub(e3.begin).toInt32(), n3 = new Arm64Relocator(e3.begin, h2);
      let r3;
      for (; 0 !== (r3 = n3.readOne()); ) {
        const e4 = n3.input, { mnemonic: s3 } = e4, c3 = e4.address.toString();
        l2.has(c3) && h2.putLabel(c3);
        let d3 = true;
        switch (s3) {
          case "b":
            h2.putBLabel(Zt(e4.operands[0])), d3 = false;
            break;
          case "b.eq":
          case "b.ne":
          case "b.le":
          case "b.gt":
            h2.putBCondLabel(s3.substr(2), Zt(e4.operands[0])), d3 = false;
            break;
          case "cbz": {
            const t4 = e4.operands;
            h2.putCbzRegLabel(t4[0].value, Zt(t4[1])), d3 = false;
            break;
          }
          case "cbnz": {
            const t4 = e4.operands;
            h2.putCbnzRegLabel(t4[0].value, Zt(t4[1])), d3 = false;
            break;
          }
          case "tbz": {
            const t4 = e4.operands;
            h2.putTbzRegImmLabel(t4[0].value, t4[1].value.valueOf(), Zt(t4[2])), d3 = false;
            break;
          }
          case "tbnz": {
            const t4 = e4.operands;
            h2.putTbnzRegImmLabel(t4[0].value, t4[1].value.valueOf(), Zt(t4[2])), d3 = false;
            break;
          }
          case "str": {
            const t4 = e4.operands, n4 = t4[0].value, r4 = t4[1].value, a3 = r4.disp;
            "xzr" === n4 && a3 === o2 ? (_2 = r4.base, h2.putPushRegReg("x0", "lr"), h2.putMovRegReg("x0", _2), h2.putBlImm(p2), h2.putPopRegReg("x0", "lr"), f2 = true, d3 = false) : i2.has(a3) && r4.base === _2 && (d3 = false);
            break;
          }
          case "ldr": {
            const t4 = e4.operands, n4 = t4[1].value;
            "x" === n4.base[0] && n4.disp === ie && (m2 = t4[0].value);
            break;
          }
          case "blr":
            e4.operands[0].value === m2 && (h2.putLdrRegRegOffset("x0", "x0", 8), h2.putCallAddressWithArguments(a2, ["x0"]), f2 = true, m2 = null, d3 = false);
        }
        if (d3 ? n3.writeAll() : n3.skipOne(), r3 === t3) break;
      }
      n3.dispose();
    }), h2.dispose(), f2 || Gt();
    return new NativeFunction(t2, "void", ["pointer"], Ee);
  } };
  function Jt(e2, t2, n2) {
    const r2 = Fe(), o2 = t2.handle.readPointer();
    let i2;
    const a2 = r2.find("_ZN3art3JNIILb1EE14ExceptionClearEP7_JNIEnv");
    let s2;
    i2 = null !== a2 ? a2 : o2.add(ie).readPointer();
    const l2 = r2.find("_ZN3art3JNIILb1EE10FatalErrorEP7_JNIEnvPKc");
    s2 = null !== l2 ? l2 : o2.add(ae).readPointer();
    const c2 = $t[Process.arch];
    if (void 0 === c2) throw new Error("Not yet implemented for " + Process.arch);
    let d2 = null;
    const u2 = pe(e2).offset, h2 = u2.exception, p2 = /* @__PURE__ */ new Set(), f2 = u2.isExceptionReportedToInstrumentation;
    null !== f2 && p2.add(f2);
    const _2 = u2.throwLocation;
    null !== _2 && (p2.add(_2), p2.add(_2 + X), p2.add(_2 + 2 * X));
    const m2 = Memory.alloc(65536);
    return Memory.patchCode(m2, 65536, (e3) => {
      d2 = c2(e3, m2, i2, s2, h2, p2, n2);
    }), d2._code = m2, d2._callback = n2, d2;
  }
  function Bt(e2, t2, n2, r2, o2, i2, a2) {
    const s2 = {}, l2 = /* @__PURE__ */ new Set(), c2 = [n2];
    for (; c2.length > 0; ) {
      let e3 = c2.shift();
      if (Object.values(s2).some(({ begin: t4, end: n4 }) => e3.compare(t4) >= 0 && e3.compare(n4) < 0)) continue;
      const t3 = e3.toString();
      let n3 = { begin: e3 }, o3 = null, i3 = false;
      do {
        if (e3.equals(r2)) {
          i3 = true;
          break;
        }
        const a3 = Instruction.parse(e3);
        o3 = a3;
        const d3 = s2[a3.address.toString()];
        if (void 0 !== d3) {
          delete s2[d3.begin.toString()], s2[t3] = d3, d3.begin = n3.begin, n3 = null;
          break;
        }
        let u3 = null;
        switch (a3.mnemonic) {
          case "jmp":
            u3 = ptr(a3.operands[0].value), i3 = true;
            break;
          case "je":
          case "jg":
          case "jle":
          case "jne":
          case "js":
            u3 = ptr(a3.operands[0].value);
            break;
          case "ret":
            i3 = true;
        }
        null !== u3 && (l2.add(u3.toString()), c2.push(u3), c2.sort((e4, t4) => e4.compare(t4))), e3 = a3.next;
      } while (!i3);
      null !== n3 && (n3.end = o3.address.add(o3.size), s2[t3] = n3);
    }
    const d2 = Object.keys(s2).map((e3) => s2[e3]);
    d2.sort((e3, t3) => e3.begin.compare(t3.begin));
    const u2 = s2[n2.toString()];
    d2.splice(d2.indexOf(u2), 1), d2.unshift(u2);
    const h2 = new X86Writer(e2, { pc: t2 });
    let p2 = false, f2 = null;
    return d2.forEach((e3) => {
      const t3 = e3.end.sub(e3.begin).toInt32(), n3 = new X86Relocator(e3.begin, h2);
      let r3;
      for (; 0 !== (r3 = n3.readOne()); ) {
        const e4 = n3.input, { mnemonic: s3 } = e4, c3 = e4.address.toString();
        l2.has(c3) && h2.putLabel(c3);
        let d3 = true;
        switch (s3) {
          case "jmp":
            h2.putJmpNearLabel(Zt(e4.operands[0])), d3 = false;
            break;
          case "je":
          case "jg":
          case "jle":
          case "jne":
          case "js":
            h2.putJccNearLabel(s3, Zt(e4.operands[0]), "no-hint"), d3 = false;
            break;
          case "mov": {
            const [t4, n4] = e4.operands;
            if ("mem" === t4.type && "imm" === n4.type) {
              const e5 = t4.value, r4 = e5.disp;
              if (r4 === o2 && 0 === n4.value.valueOf()) {
                if (f2 = e5.base, h2.putPushfx(), h2.putPushax(), h2.putMovRegReg("xbp", "xsp"), 4 === X) h2.putAndRegU32("esp", 4294967280);
                else {
                  const e6 = "rdi" !== f2 ? "rdi" : "rsi";
                  h2.putMovRegU64(e6, uint64("0xfffffffffffffff0")), h2.putAndRegReg("rsp", e6);
                }
                h2.putCallAddressWithAlignedArguments(a2, [f2]), h2.putMovRegReg("xsp", "xbp"), h2.putPopax(), h2.putPopfx(), p2 = true, d3 = false;
              } else i2.has(r4) && e5.base === f2 && (d3 = false);
            }
            break;
          }
          case "call": {
            const t4 = e4.operands[0];
            "mem" === t4.type && t4.value.disp === ie && (4 === X ? (h2.putPopReg("eax"), h2.putMovRegRegOffsetPtr("eax", "eax", 4), h2.putPushReg("eax")) : h2.putMovRegRegOffsetPtr("rdi", "rdi", 8), h2.putCallAddressWithArguments(a2, []), p2 = true, d3 = false);
            break;
          }
        }
        if (d3 ? n3.writeAll() : n3.skipOne(), r3 === t3) break;
      }
      n3.dispose();
    }), h2.dispose(), p2 || Gt(), new NativeFunction(t2, "void", ["pointer"], Ee);
  }
  function Gt() {
    throw new Error("Unable to parse ART internals; please file a bug");
  }
  function Zt(e2) {
    return ptr(e2.value).toString();
  }
  function Ht(e2, t2) {
    const { arch: n2 } = Process;
    switch (n2) {
      case "ia32":
      case "arm64": {
        let r2;
        r2 = "ia32" === n2 ? ft(64, (n3) => {
          const r3 = 1 + t2.length, o3 = 4 * r3;
          n3.putSubRegImm("esp", o3);
          for (let e3 = 0; e3 !== r3; e3++) {
            const t3 = 4 * e3;
            n3.putMovRegRegOffsetPtr("eax", "esp", o3 + 4 + t3), n3.putMovRegOffsetPtrReg("esp", t3, "eax");
          }
          n3.putCallAddress(e2), n3.putAddRegImm("esp", o3 - 4), n3.putRet();
        }) : ft(32, (n3) => {
          n3.putMovRegReg("x8", "x0"), t2.forEach((e3, t3) => {
            n3.putMovRegReg("x" + t3, "x" + (t3 + 1));
          }), n3.putLdrRegAddress("x7", e2), n3.putBrReg("x7");
        });
        const o2 = new NativeFunction(r2, "void", ["pointer"].concat(t2), Ee), i2 = function(...e3) {
          o2(...e3);
        };
        return i2.handle = r2, i2.impl = e2, i2;
      }
      default: {
        const n3 = new NativeFunction(e2, "void", ["pointer"].concat(t2), Ee);
        return n3.impl = e2, n3;
      }
    }
  }
  class qt {
    constructor() {
      this.handle = Memory.alloc(le);
    }
    dispose() {
      const [e2, t2] = this._getData();
      t2 || Fe().$delete(e2);
    }
    disposeToString() {
      const e2 = this.toString();
      return this.dispose(), e2;
    }
    toString() {
      const [e2] = this._getData();
      return e2.readUtf8String();
    }
    _getData() {
      const e2 = this.handle, t2 = !(1 & e2.readU8());
      return [t2 ? e2.add(1) : e2.add(2 * X).readPointer(), t2];
    }
  }
  class Wt {
    $delete() {
      this.dispose(), Fe().$delete(this);
    }
    constructor(e2, t2) {
      this.handle = e2, this._begin = e2, this._end = e2.add(X), this._storage = e2.add(2 * X), this._elementSize = t2;
    }
    init() {
      this.begin = NULL, this.end = NULL, this.storage = NULL;
    }
    dispose() {
      Fe().$delete(this.begin);
    }
    get begin() {
      return this._begin.readPointer();
    }
    set begin(e2) {
      this._begin.writePointer(e2);
    }
    get end() {
      return this._end.readPointer();
    }
    set end(e2) {
      this._end.writePointer(e2);
    }
    get storage() {
      return this._storage.readPointer();
    }
    set storage(e2) {
      this._storage.writePointer(e2);
    }
    get size() {
      return this.end.sub(this.begin).toInt32() / this._elementSize;
    }
  }
  class Kt extends Wt {
    static $new() {
      const e2 = new Kt(Fe().$new(ce));
      return e2.init(), e2;
    }
    constructor(e2) {
      super(e2, X);
    }
    get handles() {
      const e2 = [];
      let t2 = this.begin;
      const n2 = this.end;
      for (; !t2.equals(n2); ) e2.push(t2.readPointer()), t2 = t2.add(X);
      return e2;
    }
  }
  const Qt = X, Xt = Qt + 4;
  class Yt {
    $delete() {
      this.dispose(), Fe().$delete(this);
    }
    constructor(e2) {
      this.handle = e2, this._link = e2.add(0), this._numberOfReferences = e2.add(Qt);
    }
    init(e2, t2) {
      this.link = e2, this.numberOfReferences = t2;
    }
    dispose() {
    }
    get link() {
      return new Yt(this._link.readPointer());
    }
    set link(e2) {
      this._link.writePointer(e2);
    }
    get numberOfReferences() {
      return this._numberOfReferences.readS32();
    }
    set numberOfReferences(e2) {
      this._numberOfReferences.writeS32(e2);
    }
  }
  const en = function(e2) {
    const t2 = e2 % X;
    if (0 !== t2) return e2 + X - t2;
    return e2;
  }(Xt), tn = en + X, nn = tn + X;
  class rn extends Yt {
    static $new(e2, t2) {
      const n2 = new rn(Fe().$new(nn));
      return n2.init(e2, t2), n2;
    }
    constructor(e2) {
      super(e2), this._self = e2.add(en), this._currentScope = e2.add(tn);
      const t2 = (64 - X - 4 - 4) / 4;
      this._scopeLayout = on.layoutForCapacity(t2), this._topHandleScopePtr = null;
    }
    init(e2, t2) {
      const n2 = e2.add(pe(t2).offset.topHandleScope);
      this._topHandleScopePtr = n2, super.init(n2.readPointer(), -1), this.self = e2, this.currentScope = on.$new(this._scopeLayout), n2.writePointer(this);
    }
    dispose() {
      let e2;
      for (this._topHandleScopePtr.writePointer(this.link); null !== (e2 = this.currentScope); ) {
        const t2 = e2.link;
        e2.$delete(), this.currentScope = t2;
      }
    }
    get self() {
      return this._self.readPointer();
    }
    set self(e2) {
      this._self.writePointer(e2);
    }
    get currentScope() {
      const e2 = this._currentScope.readPointer();
      return e2.isNull() ? null : new on(e2, this._scopeLayout);
    }
    set currentScope(e2) {
      this._currentScope.writePointer(e2);
    }
    newHandle(e2) {
      return this.currentScope.newHandle(e2);
    }
  }
  class on extends Yt {
    static $new(e2) {
      const t2 = new on(Fe().$new(e2.size), e2);
      return t2.init(), t2;
    }
    constructor(e2, t2) {
      super(e2);
      const { offset: n2 } = t2;
      this._refsStorage = e2.add(n2.refsStorage), this._pos = e2.add(n2.pos), this._layout = t2;
    }
    init() {
      super.init(NULL, this._layout.numberOfReferences), this.pos = 0;
    }
    get pos() {
      return this._pos.readU32();
    }
    set pos(e2) {
      this._pos.writeU32(e2);
    }
    newHandle(e2) {
      const t2 = this.pos, n2 = this._refsStorage.add(4 * t2);
      return n2.writeS32(e2.toInt32()), this.pos = t2 + 1, n2;
    }
    static layoutForCapacity(e2) {
      const t2 = Xt + 4 * e2;
      return { size: t2 + 4, numberOfReferences: e2, offset: { refsStorage: Xt, pos: t2 } };
    }
  }
  const an = { arm: function(e2, t2) {
    const n2 = Process.pageSize, r2 = Memory.alloc(n2);
    Memory.protect(r2, n2, "rwx");
    const o2 = new NativeCallback(t2, "void", ["pointer"]);
    r2._onMatchCallback = o2;
    const i2 = [26625, 18947, 17041, 53505, 19202, 18200, 18288, 48896], a2 = 2 * i2.length, s2 = a2 + 4, l2 = s2 + 4;
    return Memory.patchCode(r2, l2, function(t3) {
      i2.forEach((e3, n3) => {
        t3.add(2 * n3).writeU16(e3);
      }), t3.add(a2).writeS32(e2), t3.add(s2).writePointer(o2);
    }), r2.or(1);
  }, arm64: function(e2, t2) {
    const n2 = Process.pageSize, r2 = Memory.alloc(n2);
    Memory.protect(r2, n2, "rwx");
    const o2 = new NativeCallback(t2, "void", ["pointer"]);
    r2._onMatchCallback = o2;
    const i2 = [3107979265, 402653378, 1795293247, 1409286241, 1476395139, 3592355936, 3596551104], a2 = 4 * i2.length, s2 = a2 + 4, l2 = s2 + 8;
    return Memory.patchCode(r2, l2, function(t3) {
      i2.forEach((e3, n3) => {
        t3.add(4 * n3).writeU32(e3);
      }), t3.add(a2).writeS32(e2), t3.add(s2).writePointer(o2);
    }), r2;
  } };
  function sn(e2, t2) {
    return (an[Process.arch] || ln)(e2, t2);
  }
  function ln(e2, t2) {
    return new NativeCallback((n2) => {
      n2.readS32() === e2 && t2(n2);
    }, "void", ["pointer", "pointer"]);
  }
  const cn = Object.freeze(Object.defineProperty({ __proto__: null, ArtMethod: ut, ArtStackVisitor: class {
    constructor(e2, t2, n2, r2 = 0, o2 = true) {
      const i2 = Fe(), a2 = 3 * X, s2 = Memory.alloc(512 + a2);
      i2["art::StackVisitor::StackVisitor"](s2, e2, t2, dt[n2], r2, o2 ? 1 : 0);
      const l2 = s2.add(512);
      s2.writePointer(l2);
      const c2 = new NativeCallback(this._visitFrame.bind(this), "bool", ["pointer"]);
      l2.add(2 * X).writePointer(c2), this.handle = s2, this._onVisitFrame = c2;
      const d2 = s2.add(4 === X ? 12 : 24);
      this._curShadowFrame = d2, this._curQuickFrame = d2.add(X), this._curQuickFramePc = d2.add(2 * X), this._curOatQuickMethodHeader = d2.add(3 * X), this._getMethodImpl = i2["art::StackVisitor::GetMethod"], this._descLocImpl = i2["art::StackVisitor::DescribeLocation"], this._getCQFIImpl = i2["art::StackVisitor::GetCurrentQuickFrameInfo"];
    }
    walkStack(e2 = false) {
      Fe()["art::StackVisitor::WalkStack"](this.handle, e2 ? 1 : 0);
    }
    _visitFrame() {
      return this.visitFrame() ? 1 : 0;
    }
    visitFrame() {
      throw new Error("Subclass must implement visitFrame");
    }
    getMethod() {
      const e2 = this._getMethodImpl(this.handle);
      return e2.isNull() ? null : new ut(e2);
    }
    getCurrentQuickFramePc() {
      return this._curQuickFramePc.readPointer();
    }
    getCurrentQuickFrame() {
      return this._curQuickFrame.readPointer();
    }
    getCurrentShadowFrame() {
      return this._curShadowFrame.readPointer();
    }
    describeLocation() {
      const e2 = new qt();
      return this._descLocImpl(e2, this.handle), e2.disposeToString();
    }
    getCurrentOatQuickMethodHeader() {
      return this._curOatQuickMethodHeader.readPointer();
    }
    getCurrentQuickFrameInfo() {
      return this._getCQFIImpl(this.handle);
    }
  }, DVM_JNI_ENV_OFFSET_SELF: 12, HandleVector: Kt, VariableSizedHandleScope: rn, backtrace: wt, deoptimizeBootImage: Ft, deoptimizeEverything: Ot, deoptimizeMethod: Ut, ensureClassInitialized: function(e2, t2) {
    "art" === Fe().flavor && e2.getClassName(t2);
  }, getAndroidApiLevel: be, getAndroidVersion: me, getApi: Fe, getArtApexVersion: ye, getArtClassSpec: He, getArtFieldSpec: qe, getArtMethodSpec: he, getArtThreadFromEnv: Xe, getArtThreadSpec: pe, makeArtClassLoaderVisitor: ct, makeArtClassVisitor: st, makeMethodMangler: function(e2) {
    return new ke(e2);
  }, makeObjectVisitorPredicate: sn, revertGlobalPatches: St, translateMethod: function(e2) {
    return Ce.replacedMethods.translate(e2);
  }, withAllArtThreadsSuspended: it, withRunnableArtThread: rt }, Symbol.toStringTag, { value: "Module" })), { pointerSize: dn } = Process, un = 33554432, hn = 67108864, pn = 134217728, fn = { exceptions: "propagate" }, _n = p(function() {
    const e2 = En(), { version: t2 } = e2;
    let n2;
    n2 = t2 >= 17 ? "method:early" : t2 >= 9 && t2 <= 16 ? "const-method" : "method:late";
    const r2 = e2["Method::size"](1) * dn, o2 = 4 * dn, i2 = "method:early" === n2 ? dn : 0, a2 = o2 + i2, s2 = a2 + 4, l2 = s2 + 4 + 8, c2 = l2 + dn, d2 = 0 !== i2 ? o2 : c2, u2 = 8 + dn, h2 = u2 + dn, p2 = "const-method" === n2 ? dn : 0, f2 = h2 + p2;
    return { getAdapterPointer: 0 !== p2 ? function(e3, t3) {
      return t3.add(h2);
    } : function(e3, t3) {
      return e3.add(d2);
    }, method: { size: r2, constMethodOffset: dn, methodDataOffset: 2 * dn, methodCountersOffset: 3 * dn, accessFlagsOffset: a2, vtableIndexOffset: s2, i2iEntryOffset: l2, nativeFunctionOffset: r2 - 2 * dn, signatureHandlerOffset: r2 - dn }, constMethod: { constantPoolOffset: 8, stackmapDataOffset: u2, sizeOffset: f2, methodIdnumOffset: f2 + 14 }, constantPool: { cacheOffset: 2 * dn, instanceKlassOffset: 3 * dn } };
  }), mn = p(function() {
    const { version: e2, createNewDefaultVtableIndices: t2 } = En(), n2 = An[Process.arch];
    if (void 0 === n2) throw new Error(`Missing vtable offset parser for ${Process.arch}`);
    const r2 = h(t2, n2, { limit: 32 });
    if (null === r2) throw new Error("Unable to deduce vtable offset");
    return { vtableOffset: r2, methodsOffset: r2 - 7 * dn, memberNamesOffset: r2 - 17 * dn, oopMapCacheOffset: r2 - (e2 >= 10 && e2 <= 11 || e2 >= 15 ? 17 : 18) * dn };
  }), gn = p(function() {
    const { vtableRedefineClasses: e2, redefineClassesDoIt: t2, redefineClassesDoItPrologue: n2, redefineClassesDoItEpilogue: r2, redefineClassesOnError: o2, redefineClassesAllow: i2, redefineClassesDispose0: a2, redefineClassesDispose1: s2, "VMThread::execute": l2 } = En(), c2 = e2.add(2 * dn), d2 = 15 * dn, u2 = Memory.dup(c2, d2), h2 = new NativeCallback(() => {
    }, "void", ["pointer"]);
    let p2, f2, _2;
    for (let e3 = 0; e3 !== d2; e3 += dn) {
      const l3 = u2.add(e3), c3 = l3.readPointer();
      void 0 !== o2 && c3.equals(o2) || void 0 !== a2 && c3.equals(a2) || void 0 !== s2 && c3.equals(s2) ? l3.writePointer(h2) : c3.equals(t2) ? p2 = e3 : c3.equals(n2) ? (f2 = e3, l3.writePointer(i2)) : c3.equals(r2) && (_2 = e3, l3.writePointer(h2));
    }
    return { execute: l2, emptyCallback: h2, vtable: u2, vtableSize: d2, doItOffset: p2, prologueOffset: f2, epilogueOffset: _2 };
  });
  let bn = null, yn = false;
  const vn = /* @__PURE__ */ new Map(), wn = /* @__PURE__ */ new Map();
  function En() {
    return null === bn && (bn = function() {
      const e2 = Process.enumerateModules().filter((e3) => /jvm.(dll|dylib|so)$/.test(e3.name));
      if (0 === e2.length) return null;
      const t2 = e2[0], n2 = { flavor: "jvm" }, r2 = "windows" === Process.platform ? [{ module: t2, functions: { JNI_GetCreatedJavaVMs: ["JNI_GetCreatedJavaVMs", "int", ["pointer", "int", "pointer"]], JVM_Sleep: ["JVM_Sleep", "void", ["pointer", "pointer", "long"]], "VMThread::execute": ["VMThread::execute", "void", ["pointer"]], "Method::size": ["Method::size", "int", ["int"]], "Method::set_native_function": ["Method::set_native_function", "void", ["pointer", "pointer", "int"]], "Method::clear_native_function": ["Method::clear_native_function", "void", ["pointer"]], "Method::jmethod_id": ["Method::jmethod_id", "pointer", ["pointer"]], "ClassLoaderDataGraph::classes_do": ["ClassLoaderDataGraph::classes_do", "void", ["pointer"]], "NMethodSweeper::sweep_code_cache": ["NMethodSweeper::sweep_code_cache", "void", []], "OopMapCache::flush_obsolete_entries": ["OopMapCache::flush_obsolete_entries", "void", ["pointer"]] }, variables: { "VM_RedefineClasses::`vftable'": function(e3) {
        this.vtableRedefineClasses = e3;
      }, "VM_RedefineClasses::doit": function(e3) {
        this.redefineClassesDoIt = e3;
      }, "VM_RedefineClasses::doit_prologue": function(e3) {
        this.redefineClassesDoItPrologue = e3;
      }, "VM_RedefineClasses::doit_epilogue": function(e3) {
        this.redefineClassesDoItEpilogue = e3;
      }, "VM_RedefineClasses::allow_nested_vm_operations": function(e3) {
        this.redefineClassesAllow = e3;
      }, "NMethodSweeper::_traversals": function(e3) {
        this.traversals = e3;
      }, "NMethodSweeper::_should_sweep": function(e3) {
        this.shouldSweep = e3;
      } }, optionals: [] }] : [{ module: t2, functions: { JNI_GetCreatedJavaVMs: ["JNI_GetCreatedJavaVMs", "int", ["pointer", "int", "pointer"]], _ZN6Method4sizeEb: ["Method::size", "int", ["int"]], _ZN6Method19set_native_functionEPhb: ["Method::set_native_function", "void", ["pointer", "pointer", "int"]], _ZN6Method21clear_native_functionEv: ["Method::clear_native_function", "void", ["pointer"]], _ZN6Method24restore_unshareable_infoEP10JavaThread: ["Method::restore_unshareable_info", "void", ["pointer", "pointer"]], _ZN6Method24restore_unshareable_infoEP6Thread: ["Method::restore_unshareable_info", "void", ["pointer", "pointer"]], _ZN6Method11link_methodERK12methodHandleP10JavaThread: ["Method::link_method", "void", ["pointer", "pointer", "pointer"]], _ZN6Method10jmethod_idEv: ["Method::jmethod_id", "pointer", ["pointer"]], _ZN6Method10clear_codeEv: function(e3) {
        const t3 = new NativeFunction(e3, "void", ["pointer"], fn);
        this["Method::clear_code"] = function(e4) {
          t3(e4);
        };
      }, _ZN6Method10clear_codeEb: function(e3) {
        const t3 = new NativeFunction(e3, "void", ["pointer", "int"], fn), n3 = 0;
        this["Method::clear_code"] = function(e4) {
          t3(e4, n3);
        };
      }, _ZN18VM_RedefineClasses19mark_dependent_codeEP13InstanceKlass: ["VM_RedefineClasses::mark_dependent_code", "void", ["pointer", "pointer"]], _ZN18VM_RedefineClasses20flush_dependent_codeEv: ["VM_RedefineClasses::flush_dependent_code", "void", []], _ZN18VM_RedefineClasses20flush_dependent_codeEP13InstanceKlassP6Thread: ["VM_RedefineClasses::flush_dependent_code", "void", ["pointer", "pointer", "pointer"]], _ZN18VM_RedefineClasses20flush_dependent_codeE19instanceKlassHandleP6Thread: ["VM_RedefineClasses::flush_dependent_code", "void", ["pointer", "pointer", "pointer"]], _ZN19ResolvedMethodTable21adjust_method_entriesEPb: ["ResolvedMethodTable::adjust_method_entries", "void", ["pointer"]], _ZN15MemberNameTable21adjust_method_entriesEP13InstanceKlassPb: ["MemberNameTable::adjust_method_entries", "void", ["pointer", "pointer", "pointer"]], _ZN17ConstantPoolCache21adjust_method_entriesEPb: function(e3) {
        const t3 = new NativeFunction(e3, "void", ["pointer", "pointer"], fn);
        this["ConstantPoolCache::adjust_method_entries"] = function(e4, n3, r3) {
          t3(e4, r3);
        };
      }, _ZN17ConstantPoolCache21adjust_method_entriesEP13InstanceKlassPb: function(e3) {
        const t3 = new NativeFunction(e3, "void", ["pointer", "pointer", "pointer"], fn);
        this["ConstantPoolCache::adjust_method_entries"] = function(e4, n3, r3) {
          t3(e4, n3, r3);
        };
      }, _ZN20ClassLoaderDataGraph10classes_doEP12KlassClosure: ["ClassLoaderDataGraph::classes_do", "void", ["pointer"]], _ZN20ClassLoaderDataGraph22clean_deallocate_listsEb: ["ClassLoaderDataGraph::clean_deallocate_lists", "void", ["int"]], _ZN10JavaThread27thread_from_jni_environmentEP7JNIEnv_: ["JavaThread::thread_from_jni_environment", "pointer", ["pointer"]], _ZN8VMThread7executeEP12VM_Operation: ["VMThread::execute", "void", ["pointer"]], _ZN11OopMapCache22flush_obsolete_entriesEv: ["OopMapCache::flush_obsolete_entries", "void", ["pointer"]], _ZN14NMethodSweeper11force_sweepEv: ["NMethodSweeper::force_sweep", "void", []], _ZN14NMethodSweeper16sweep_code_cacheEv: ["NMethodSweeper::sweep_code_cache", "void", []], _ZN14NMethodSweeper17sweep_in_progressEv: ["NMethodSweeper::sweep_in_progress", "bool", []], JVM_Sleep: ["JVM_Sleep", "void", ["pointer", "pointer", "long"]] }, variables: { _ZN18VM_RedefineClasses14_the_class_oopE: function(e3) {
        this.redefineClass = e3;
      }, _ZN18VM_RedefineClasses10_the_classE: function(e3) {
        this.redefineClass = e3;
      }, _ZN18VM_RedefineClasses25AdjustCpoolCacheAndVtable8do_klassEP5Klass: function(e3) {
        this.doKlass = e3;
      }, _ZN18VM_RedefineClasses22AdjustAndCleanMetadata8do_klassEP5Klass: function(e3) {
        this.doKlass = e3;
      }, _ZTV18VM_RedefineClasses: function(e3) {
        this.vtableRedefineClasses = e3;
      }, _ZN18VM_RedefineClasses4doitEv: function(e3) {
        this.redefineClassesDoIt = e3;
      }, _ZN18VM_RedefineClasses13doit_prologueEv: function(e3) {
        this.redefineClassesDoItPrologue = e3;
      }, _ZN18VM_RedefineClasses13doit_epilogueEv: function(e3) {
        this.redefineClassesDoItEpilogue = e3;
      }, _ZN18VM_RedefineClassesD0Ev: function(e3) {
        this.redefineClassesDispose0 = e3;
      }, _ZN18VM_RedefineClassesD1Ev: function(e3) {
        this.redefineClassesDispose1 = e3;
      }, _ZNK18VM_RedefineClasses26allow_nested_vm_operationsEv: function(e3) {
        this.redefineClassesAllow = e3;
      }, _ZNK18VM_RedefineClasses14print_on_errorEP12outputStream: function(e3) {
        this.redefineClassesOnError = e3;
      }, _ZN13InstanceKlass33create_new_default_vtable_indicesEiP10JavaThread: function(e3) {
        this.createNewDefaultVtableIndices = e3;
      }, _ZN13InstanceKlass33create_new_default_vtable_indicesEiP6Thread: function(e3) {
        this.createNewDefaultVtableIndices = e3;
      }, _ZN19Abstract_VM_Version19jre_release_versionEv: function(e3) {
        const t3 = new NativeFunction(e3, "pointer", [], fn)().readCString();
        this.version = t3.startsWith("1.8") ? 8 : t3.startsWith("9.") ? 9 : parseInt(t3.slice(0, 2), 10), this.versionS = t3;
      }, _ZN14NMethodSweeper11_traversalsE: function(e3) {
        this.traversals = e3;
      }, _ZN14NMethodSweeper21_sweep_fractions_leftE: function(e3) {
        this.fractions = e3;
      }, _ZN14NMethodSweeper13_should_sweepE: function(e3) {
        this.shouldSweep = e3;
      } }, optionals: ["_ZN6Method24restore_unshareable_infoEP10JavaThread", "_ZN6Method24restore_unshareable_infoEP6Thread", "_ZN6Method11link_methodERK12methodHandleP10JavaThread", "_ZN6Method10clear_codeEv", "_ZN6Method10clear_codeEb", "_ZN18VM_RedefineClasses19mark_dependent_codeEP13InstanceKlass", "_ZN18VM_RedefineClasses20flush_dependent_codeEv", "_ZN18VM_RedefineClasses20flush_dependent_codeEP13InstanceKlassP6Thread", "_ZN18VM_RedefineClasses20flush_dependent_codeE19instanceKlassHandleP6Thread", "_ZN19ResolvedMethodTable21adjust_method_entriesEPb", "_ZN15MemberNameTable21adjust_method_entriesEP13InstanceKlassPb", "_ZN17ConstantPoolCache21adjust_method_entriesEPb", "_ZN17ConstantPoolCache21adjust_method_entriesEP13InstanceKlassPb", "_ZN20ClassLoaderDataGraph22clean_deallocate_listsEb", "_ZN10JavaThread27thread_from_jni_environmentEP7JNIEnv_", "_ZN14NMethodSweeper11force_sweepEv", "_ZN14NMethodSweeper17sweep_in_progressEv", "_ZN18VM_RedefineClasses14_the_class_oopE", "_ZN18VM_RedefineClasses10_the_classE", "_ZN18VM_RedefineClasses25AdjustCpoolCacheAndVtable8do_klassEP5Klass", "_ZN18VM_RedefineClasses22AdjustAndCleanMetadata8do_klassEP5Klass", "_ZN18VM_RedefineClassesD0Ev", "_ZN18VM_RedefineClassesD1Ev", "_ZNK18VM_RedefineClasses14print_on_errorEP12outputStream", "_ZN13InstanceKlass33create_new_default_vtable_indicesEiP10JavaThread", "_ZN13InstanceKlass33create_new_default_vtable_indicesEiP6Thread", "_ZN14NMethodSweeper21_sweep_fractions_leftE"] }], a2 = [];
      if (r2.forEach(function(e3) {
        const t3 = e3.module, r3 = e3.functions || {}, o2 = e3.variables || {}, i2 = new Set(e3.optionals || []), s2 = t3.enumerateExports().reduce(function(e4, t4) {
          return e4[t4.name] = t4, e4;
        }, {}), l3 = t3.enumerateSymbols().reduce(function(e4, t4) {
          return e4[t4.name] = t4, e4;
        }, s2);
        Object.keys(r3).forEach(function(e4) {
          const t4 = l3[e4];
          if (void 0 !== t4) {
            const o3 = r3[e4];
            "function" == typeof o3 ? o3.call(n2, t4.address) : n2[o3[0]] = new NativeFunction(t4.address, o3[1], o3[2], fn);
          } else i2.has(e4) || a2.push(e4);
        }), Object.keys(o2).forEach(function(e4) {
          const t4 = l3[e4];
          if (void 0 !== t4) {
            o2[e4].call(n2, t4.address);
          } else i2.has(e4) || a2.push(e4);
        });
      }), a2.length > 0) throw new Error("Java API only partially available; please file a bug. Missing: " + a2.join(", "));
      const l2 = Memory.alloc(dn), c2 = Memory.alloc(4);
      if (o("JNI_GetCreatedJavaVMs", n2.JNI_GetCreatedJavaVMs(l2, 1, c2)), 0 === c2.readInt()) return null;
      n2.vm = l2.readPointer();
      const u2 = "windows" === Process.platform ? { $new: ["??2@YAPEAX_K@Z", "pointer", ["ulong"]], $delete: ["??3@YAXPEAX@Z", "void", ["pointer"]] } : { $new: ["_Znwm", "pointer", ["ulong"]], $delete: ["_ZdlPv", "void", ["pointer"]] };
      for (const [e3, [t3, r3, o2]] of Object.entries(u2)) {
        let i2 = Module.findGlobalExportByName(t3);
        if (null === i2 && (i2 = DebugSymbol.fromName(t3).address, i2.isNull())) throw new Error(`unable to find C++ allocator API, missing: '${t3}'`);
        n2[e3] = new NativeFunction(i2, r3, o2, fn);
      }
      n2.jvmti = function(e3) {
        const t3 = new Q(e3);
        let n3;
        return t3.perform(() => {
          const e4 = t3.tryGetEnvHandle(i);
          if (null === e4) throw new Error("JVMTI not available");
          n3 = new d(e4, t3);
          const r3 = Memory.alloc(8);
          r3.writeU64(s);
          o("getEnvJvmti::AddCapabilities", n3.addCapabilities(r3));
        }), n3;
      }(n2), void 0 === n2["JavaThread::thread_from_jni_environment"] && (n2["JavaThread::thread_from_jni_environment"] = function(e3) {
        let t3 = null;
        const n3 = Sn[Process.arch];
        if (void 0 !== n3) {
          const r3 = new Q(e3).perform((e4) => e4.handle.readPointer().add(6 * dn).readPointer());
          t3 = h(r3, n3, { limit: 11 });
        }
        if (null === t3) return () => {
          throw new Error("Unable to make thread_from_jni_environment() helper for the current architecture");
        };
        return (e4) => e4.add(t3);
      }(n2));
      return n2;
    }()), bn;
  }
  const Sn = { x64: function(e2) {
    if ("lea" !== e2.mnemonic) return null;
    const { base: t2, disp: n2 } = e2.operands[1].value;
    if (!("rdi" === t2 && n2 < 0)) return null;
    return n2;
  } };
  function Nn(e2, t2) {
  }
  class Ln {
    constructor(e2) {
      this.methodId = e2, this.method = e2.readPointer(), this.originalMethod = null, this.newMethod = null, this.resolved = null, this.impl = null, this.key = e2.toString(16);
    }
    replace(e2, t2, n2, r2, o2) {
      const { key: i2 } = this, a2 = wn.get(i2);
      void 0 !== a2 && (wn.delete(i2), this.method = a2.method, this.originalMethod = a2.originalMethod, this.newMethod = a2.newMethod, this.resolved = a2.resolved), this.impl = e2, vn.set(i2, this), kn(r2);
    }
    revert(e2) {
      const { key: t2 } = this;
      vn.delete(t2), wn.set(t2, this), kn(e2);
    }
    resolveTarget(e2, t2, n2, r2) {
      const { resolved: o2, originalMethod: i2, methodId: a2 } = this;
      if (null !== o2) return o2;
      if (null === i2) return a2;
      i2.oldMethod.vtableIndexPtr.writeS32(-2);
      const s2 = Memory.alloc(dn);
      return s2.writePointer(this.method), this.resolved = s2, s2;
    }
  }
  function kn(e2) {
    yn || (yn = true, Script.nextTick(Cn, e2));
  }
  function Cn(e2) {
    const t2 = new Map(vn), n2 = new Map(wn);
    vn.clear(), wn.clear(), yn = false, e2.perform((e3) => {
      const r2 = En(), o2 = r2["JavaThread::thread_from_jni_environment"](e3.handle);
      let i2 = false;
      jn(() => {
        t2.forEach((e4) => {
          const { method: t3, originalMethod: n3, impl: i3, methodId: a2, newMethod: s2 } = e4;
          null === n3 ? (e4.originalMethod = Rn(t3), e4.newMethod = function(e5, t4, n4) {
            const r3 = En(), o3 = Rn(e5);
            o3.constPtr.writePointer(o3.const);
            const i4 = (256 | o3.accessFlags | un | hn | pn) >>> 0;
            if (o3.accessFlagsPtr.writeU32(i4), o3.signatureHandler.writePointer(NULL), o3.adapter.writePointer(NULL), o3.i2iEntry.writePointer(NULL), r3["Method::clear_code"](o3.method), o3.dataPtr.writePointer(NULL), o3.countersPtr.writePointer(NULL), o3.stackmapPtr.writePointer(NULL), r3["Method::clear_native_function"](o3.method), r3["Method::set_native_function"](o3.method, t4, 0), r3["Method::restore_unshareable_info"](o3.method, n4), r3.version >= 17) {
              const e6 = Memory.alloc(2 * dn);
              e6.writePointer(o3.method), e6.add(dn).writePointer(n4), r3["Method::link_method"](o3.method, e6, n4);
            }
            return o3;
          }(t3, i3, o2), In(e4.newMethod, a2, o2)) : r2["Method::set_native_function"](s2.method, i3, 0);
        }), n2.forEach((e4) => {
          const { originalMethod: t3, methodId: n3, newMethod: r3 } = e4;
          if (null !== t3) {
            !function(e6) {
              const { oldMethod: t4 } = e6;
              t4.accessFlagsPtr.writeU32(t4.accessFlags), t4.vtableIndexPtr.writeS32(t4.vtableIndex);
            }(t3);
            const e5 = t3.oldMethod;
            e5.oldMethod = r3, In(e5, n3, o2), i2 = true;
          }
        });
      }), i2 && function(e4) {
        const { fractions: t3, shouldSweep: n3, traversals: r3, "NMethodSweeper::sweep_code_cache": o3, "NMethodSweeper::sweep_in_progress": i3, "NMethodSweeper::force_sweep": a2, JVM_Sleep: s2 } = En();
        if (void 0 !== a2) Thread.sleep(0.05), a2(), Thread.sleep(0.05), a2();
        else {
          let a3 = r3.readS64();
          const l2 = a3 + 2;
          for (; l2 > a3; ) {
            t3.writeS32(1), s2(e4, NULL, 50), i3() || jn(() => {
              Thread.sleep(0.05);
            });
            0 === n3.readU8() && (t3.writeS32(1), o3()), a3 = r3.readS64();
          }
        }
      }(e3.handle);
    });
  }
  function jn(e2, t2, n2) {
    const { execute: r2, vtable: o2, vtableSize: i2, doItOffset: a2, prologueOffset: s2, epilogueOffset: l2 } = gn(), c2 = Memory.dup(o2, i2), d2 = Memory.alloc(25 * dn);
    d2.writePointer(c2);
    const u2 = new NativeCallback(e2, "void", ["pointer"]);
    c2.add(a2).writePointer(u2), r2(d2);
  }
  function Mn(e2) {
    return new Ln(e2);
  }
  function In(e2, t2, n2) {
    const { method: r2, oldMethod: o2 } = e2, i2 = En();
    e2.methodsArray.add(e2.methodIndex * dn).writePointer(r2), e2.vtableIndex >= 0 && e2.vtable.add(e2.vtableIndex * dn).writePointer(r2), t2.writePointer(r2), o2.accessFlagsPtr.writeU32((196608 | o2.accessFlags) >>> 0);
    const a2 = i2["OopMapCache::flush_obsolete_entries"];
    if (void 0 !== a2) {
      const { oopMapCache: t3 } = e2;
      t3.isNull() || a2(t3);
    }
    const s2 = i2["VM_RedefineClasses::mark_dependent_code"], l2 = i2["VM_RedefineClasses::flush_dependent_code"];
    void 0 !== s2 ? (s2(NULL, e2.instanceKlass), l2()) : l2(NULL, e2.instanceKlass, n2);
    const c2 = Memory.alloc(1);
    c2.writeU8(1), i2["ConstantPoolCache::adjust_method_entries"](e2.cache, e2.instanceKlass, c2);
    const d2 = Memory.alloc(3 * dn), u2 = Memory.alloc(dn);
    u2.writePointer(i2.doKlass), d2.writePointer(u2), d2.add(dn).writePointer(n2), d2.add(2 * dn).writePointer(n2), void 0 !== i2.redefineClass && i2.redefineClass.writePointer(e2.instanceKlass), i2["ClassLoaderDataGraph::classes_do"](d2);
    const h2 = i2["ResolvedMethodTable::adjust_method_entries"];
    if (void 0 !== h2) h2(c2);
    else {
      const { memberNames: t3 } = e2;
      if (!t3.isNull()) {
        const n3 = i2["MemberNameTable::adjust_method_entries"];
        void 0 !== n3 && n3(t3, e2.instanceKlass, c2);
      }
    }
    const p2 = i2["ClassLoaderDataGraph::clean_deallocate_lists"];
    void 0 !== p2 && p2(0);
  }
  function Rn(e2) {
    const t2 = _n(), n2 = e2.add(t2.method.constMethodOffset).readPointer(), r2 = n2.add(t2.constMethod.sizeOffset).readS32() * dn, o2 = Memory.alloc(r2 + t2.method.size);
    Memory.copy(o2, n2, r2);
    const i2 = o2.add(r2);
    Memory.copy(i2, e2, t2.method.size);
    const a2 = Pn(i2, o2, r2), s2 = Pn(e2, n2, r2);
    return a2.oldMethod = s2, a2;
  }
  function Pn(e2, t2, n2) {
    const r2 = En(), o2 = _n(), i2 = e2.add(o2.method.constMethodOffset), a2 = e2.add(o2.method.methodDataOffset), s2 = e2.add(o2.method.methodCountersOffset), l2 = e2.add(o2.method.accessFlagsOffset), c2 = l2.readU32(), d2 = o2.getAdapterPointer(e2, t2), u2 = e2.add(o2.method.i2iEntryOffset), h2 = e2.add(o2.method.signatureHandlerOffset), p2 = t2.add(o2.constMethod.constantPoolOffset).readPointer(), f2 = t2.add(o2.constMethod.stackmapDataOffset), _2 = p2.add(o2.constantPool.instanceKlassOffset).readPointer(), m2 = p2.add(o2.constantPool.cacheOffset).readPointer(), g2 = mn(), b2 = _2.add(g2.methodsOffset).readPointer(), y2 = b2.readS32(), v2 = b2.add(dn), w2 = t2.add(o2.constMethod.methodIdnumOffset).readU16(), E2 = e2.add(o2.method.vtableIndexOffset), S2 = E2.readS32(), N2 = _2.add(g2.vtableOffset), L2 = _2.add(g2.oopMapCacheOffset).readPointer(), k2 = r2.version >= 10 ? _2.add(g2.memberNamesOffset).readPointer() : NULL;
    return { method: e2, methodSize: o2.method.size, const: t2, constSize: n2, constPtr: i2, dataPtr: a2, countersPtr: s2, stackmapPtr: f2, instanceKlass: _2, methodsArray: v2, methodsCount: y2, methodIndex: w2, vtableIndex: S2, vtableIndexPtr: E2, vtable: N2, accessFlags: c2, accessFlagsPtr: l2, adapter: d2, i2iEntry: u2, signatureHandler: h2, memberNames: k2, cache: m2, oopMapCache: L2 };
  }
  const An = { x64: function(e2) {
    if ("mov" !== e2.mnemonic) return null;
    const t2 = e2.operands[0];
    if ("mem" !== t2.type) return null;
    const { value: n2 } = t2;
    if (1 !== n2.scale) return null;
    const { disp: r2 } = n2;
    if (r2 < 256) return null;
    return r2 + 16;
  } };
  let xn = Fe;
  try {
    me();
  } catch (e2) {
    xn = En;
  }
  const Tn = xn, Un = `#include <json-glib/json-glib.h>
#include <string.h>

#define kAccStatic 0x0008
#define kAccConstructor 0x00010000

typedef struct _Model Model;
typedef struct _EnumerateMethodsContext EnumerateMethodsContext;

typedef struct _JavaApi JavaApi;
typedef struct _JavaClassApi JavaClassApi;
typedef struct _JavaMethodApi JavaMethodApi;
typedef struct _JavaFieldApi JavaFieldApi;

typedef struct _JNIEnv JNIEnv;
typedef guint8 jboolean;
typedef gint32 jint;
typedef jint jsize;
typedef gpointer jobject;
typedef jobject jclass;
typedef jobject jstring;
typedef jobject jarray;
typedef jarray jobjectArray;
typedef gpointer jfieldID;
typedef gpointer jmethodID;

typedef struct _jvmtiEnv jvmtiEnv;
typedef enum
{
  JVMTI_ERROR_NONE = 0
} jvmtiError;

typedef struct _ArtApi ArtApi;
typedef guint32 ArtHeapReference;
typedef struct _ArtObject ArtObject;
typedef struct _ArtClass ArtClass;
typedef struct _ArtClassLinker ArtClassLinker;
typedef struct _ArtClassVisitor ArtClassVisitor;
typedef struct _ArtClassVisitorVTable ArtClassVisitorVTable;
typedef struct _ArtMethod ArtMethod;
typedef struct _ArtString ArtString;

typedef union _StdString StdString;
typedef struct _StdStringShort StdStringShort;
typedef struct _StdStringLong StdStringLong;

typedef void (* ArtVisitClassesFunc) (ArtClassLinker * linker, ArtClassVisitor * visitor);
typedef const char * (* ArtGetClassDescriptorFunc) (ArtClass * klass, StdString * storage);
typedef void (* ArtPrettyMethodFunc) (StdString * result, ArtMethod * method, jboolean with_signature);

struct _Model
{
  GHashTable * members;
};

struct _EnumerateMethodsContext
{
  GPatternSpec * class_query;
  GPatternSpec * method_query;
  jboolean include_signature;
  jboolean ignore_case;
  jboolean skip_system_classes;
  GHashTable * groups;
};

struct _JavaClassApi
{
  jmethodID get_declared_methods;
  jmethodID get_declared_fields;
};

struct _JavaMethodApi
{
  jmethodID get_name;
  jmethodID get_modifiers;
};

struct _JavaFieldApi
{
  jmethodID get_name;
  jmethodID get_modifiers;
};

struct _JavaApi
{
  jvmtiEnv * jvmti;
  JavaClassApi clazz;
  JavaMethodApi method;
  JavaFieldApi field;
};

struct _JNIEnv
{
  gpointer * functions;
};

struct _jvmtiEnv
{
  gpointer * functions;
};

struct _ArtApi
{
  gboolean available;

  guint class_offset_ifields;
  guint class_offset_methods;
  guint class_offset_sfields;
  guint class_offset_copied_methods_offset;

  guint method_size;
  guint method_offset_access_flags;

  guint field_size;
  guint field_offset_access_flags;

  guint alignment_padding;

  ArtClassLinker * linker;
  ArtVisitClassesFunc visit_classes;
  ArtGetClassDescriptorFunc get_class_descriptor;
  ArtPrettyMethodFunc pretty_method;

  void (* free) (gpointer mem);
};

struct _ArtObject
{
  ArtHeapReference klass;
  ArtHeapReference monitor;
};

struct _ArtClass
{
  ArtObject parent;

  ArtHeapReference class_loader;
};

struct _ArtClassVisitor
{
  ArtClassVisitorVTable * vtable;
  gpointer user_data;
};

struct _ArtClassVisitorVTable
{
  void (* reserved1) (ArtClassVisitor * self);
  void (* reserved2) (ArtClassVisitor * self);
  jboolean (* visit) (ArtClassVisitor * self, ArtClass * klass);
};

struct _ArtString
{
  ArtObject parent;

  gint32 count;
  guint32 hash_code;

  union
  {
    guint16 value[0];
    guint8 value_compressed[0];
  };
};

struct _StdStringShort
{
  guint8 size;
  gchar data[(3 * sizeof (gpointer)) - sizeof (guint8)];
};

struct _StdStringLong
{
  gsize capacity;
  gsize size;
  gchar * data;
};

union _StdString
{
  StdStringShort s;
  StdStringLong l;
};

static void model_add_method (Model * self, const gchar * name, jmethodID id, jint modifiers);
static void model_add_field (Model * self, const gchar * name, jfieldID id, jint modifiers);
static void model_free (Model * model);

static jboolean collect_matching_class_methods (ArtClassVisitor * self, ArtClass * klass);
static gchar * finalize_method_groups_to_json (GHashTable * groups);
static GPatternSpec * make_pattern_spec (const gchar * pattern, jboolean ignore_case);
static gchar * class_name_from_signature (const gchar * signature);
static gchar * format_method_signature (const gchar * name, const gchar * signature);
static void append_type (GString * output, const gchar ** type);

static gpointer read_art_array (gpointer object_base, guint field_offset, guint length_size, guint * length);

static void std_string_destroy (StdString * str);
static gchar * std_string_c_str (StdString * self);

extern GMutex lock;
extern GArray * models;
extern JavaApi java_api;
extern ArtApi art_api;

void
init (void)
{
  g_mutex_init (&lock);
  models = g_array_new (FALSE, FALSE, sizeof (Model *));
}

void
finalize (void)
{
  guint n, i;

  n = models->len;
  for (i = 0; i != n; i++)
  {
    Model * model = g_array_index (models, Model *, i);
    model_free (model);
  }

  g_array_unref (models);
  g_mutex_clear (&lock);
}

Model *
model_new (jclass class_handle,
           gpointer class_object,
           JNIEnv * env)
{
  Model * model;
  GHashTable * members;
  jvmtiEnv * jvmti = java_api.jvmti;
  gpointer * funcs = env->functions;
  jmethodID (* from_reflected_method) (JNIEnv *, jobject) = funcs[7];
  jfieldID (* from_reflected_field) (JNIEnv *, jobject) = funcs[8];
  jobject (* to_reflected_method) (JNIEnv *, jclass, jmethodID, jboolean) = funcs[9];
  jobject (* to_reflected_field) (JNIEnv *, jclass, jfieldID, jboolean) = funcs[12];
  void (* delete_local_ref) (JNIEnv *, jobject) = funcs[23];
  jobject (* call_object_method) (JNIEnv *, jobject, jmethodID, ...) = funcs[34];
  jint (* call_int_method) (JNIEnv *, jobject, jmethodID, ...) = funcs[49];
  const char * (* get_string_utf_chars) (JNIEnv *, jstring, jboolean *) = funcs[169];
  void (* release_string_utf_chars) (JNIEnv *, jstring, const char *) = funcs[170];
  jsize (* get_array_length) (JNIEnv *, jarray) = funcs[171];
  jobject (* get_object_array_element) (JNIEnv *, jobjectArray, jsize) = funcs[173];
  jsize n, i;

  model = g_new (Model, 1);

  members = g_hash_table_new_full (g_str_hash, g_str_equal, g_free, g_free);
  model->members = members;

  if (jvmti != NULL)
  {
    gpointer * jf = jvmti->functions - 1;
    jvmtiError (* deallocate) (jvmtiEnv *, void * mem) = jf[47];
    jvmtiError (* get_class_methods) (jvmtiEnv *, jclass, jint *, jmethodID **) = jf[52];
    jvmtiError (* get_class_fields) (jvmtiEnv *, jclass, jint *, jfieldID **) = jf[53];
    jvmtiError (* get_field_name) (jvmtiEnv *, jclass, jfieldID, char **, char **, char **) = jf[60];
    jvmtiError (* get_field_modifiers) (jvmtiEnv *, jclass, jfieldID, jint *) = jf[62];
    jvmtiError (* get_method_name) (jvmtiEnv *, jmethodID, char **, char **, char **) = jf[64];
    jvmtiError (* get_method_modifiers) (jvmtiEnv *, jmethodID, jint *) = jf[66];
    jint method_count;
    jmethodID * methods;
    jint field_count;
    jfieldID * fields;
    char * name;
    jint modifiers;

    get_class_methods (jvmti, class_handle, &method_count, &methods);
    for (i = 0; i != method_count; i++)
    {
      jmethodID method = methods[i];

      get_method_name (jvmti, method, &name, NULL, NULL);
      get_method_modifiers (jvmti, method, &modifiers);

      model_add_method (model, name, method, modifiers);

      deallocate (jvmti, name);
    }
    deallocate (jvmti, methods);

    get_class_fields (jvmti, class_handle, &field_count, &fields);
    for (i = 0; i != field_count; i++)
    {
      jfieldID field = fields[i];

      get_field_name (jvmti, class_handle, field, &name, NULL, NULL);
      get_field_modifiers (jvmti, class_handle, field, &modifiers);

      model_add_field (model, name, field, modifiers);

      deallocate (jvmti, name);
    }
    deallocate (jvmti, fields);
  }
  else if (art_api.available)
  {
    gpointer elements;
    guint n, i;
    const guint field_arrays[] = {
      art_api.class_offset_ifields,
      art_api.class_offset_sfields
    };
    guint field_array_cursor;
    gboolean merged_fields = art_api.class_offset_sfields == 0;

    elements = read_art_array (class_object, art_api.class_offset_methods, sizeof (gsize), NULL);
    n = *(guint16 *) (class_object + art_api.class_offset_copied_methods_offset);
    for (i = 0; i != n; i++)
    {
      jmethodID id;
      guint32 access_flags;
      jboolean is_static;
      jobject method, name;
      const char * name_str;
      jint modifiers;

      id = elements + (i * art_api.method_size);

      access_flags = *(guint32 *) (id + art_api.method_offset_access_flags);
      if ((access_flags & kAccConstructor) != 0)
        continue;
      is_static = (access_flags & kAccStatic) != 0;
      method = to_reflected_method (env, class_handle, id, is_static);
      name = call_object_method (env, method, java_api.method.get_name);
      name_str = get_string_utf_chars (env, name, NULL);
      modifiers = access_flags & 0xffff;

      model_add_method (model, name_str, id, modifiers);

      release_string_utf_chars (env, name, name_str);
      delete_local_ref (env, name);
      delete_local_ref (env, method);
    }

    for (field_array_cursor = 0; field_array_cursor != G_N_ELEMENTS (field_arrays); field_array_cursor++)
    {
      jboolean is_static;

      if (field_arrays[field_array_cursor] == 0)
        continue;

      if (!merged_fields)
        is_static = field_array_cursor == 1;

      elements = read_art_array (class_object, field_arrays[field_array_cursor], sizeof (guint32), &n);
      for (i = 0; i != n; i++)
      {
        jfieldID id;
        guint32 access_flags;
        jobject field, name;
        const char * name_str;
        jint modifiers;

        id = elements + (i * art_api.field_size);

        access_flags = *(guint32 *) (id + art_api.field_offset_access_flags);
        if (merged_fields)
          is_static = (access_flags & kAccStatic) != 0;
        field = to_reflected_field (env, class_handle, id, is_static);
        name = call_object_method (env, field, java_api.field.get_name);
        name_str = get_string_utf_chars (env, name, NULL);
        modifiers = access_flags & 0xffff;

        model_add_field (model, name_str, id, modifiers);

        release_string_utf_chars (env, name, name_str);
        delete_local_ref (env, name);
        delete_local_ref (env, field);
      }
    }
  }
  else
  {
    jobject elements;

    elements = call_object_method (env, class_handle, java_api.clazz.get_declared_methods);
    n = get_array_length (env, elements);
    for (i = 0; i != n; i++)
    {
      jobject method, name;
      const char * name_str;
      jmethodID id;
      jint modifiers;

      method = get_object_array_element (env, elements, i);
      name = call_object_method (env, method, java_api.method.get_name);
      name_str = get_string_utf_chars (env, name, NULL);
      id = from_reflected_method (env, method);
      modifiers = call_int_method (env, method, java_api.method.get_modifiers);

      model_add_method (model, name_str, id, modifiers);

      release_string_utf_chars (env, name, name_str);
      delete_local_ref (env, name);
      delete_local_ref (env, method);
    }
    delete_local_ref (env, elements);

    elements = call_object_method (env, class_handle, java_api.clazz.get_declared_fields);
    n = get_array_length (env, elements);
    for (i = 0; i != n; i++)
    {
      jobject field, name;
      const char * name_str;
      jfieldID id;
      jint modifiers;

      field = get_object_array_element (env, elements, i);
      name = call_object_method (env, field, java_api.field.get_name);
      name_str = get_string_utf_chars (env, name, NULL);
      id = from_reflected_field (env, field);
      modifiers = call_int_method (env, field, java_api.field.get_modifiers);

      model_add_field (model, name_str, id, modifiers);

      release_string_utf_chars (env, name, name_str);
      delete_local_ref (env, name);
      delete_local_ref (env, field);
    }
    delete_local_ref (env, elements);
  }

  g_mutex_lock (&lock);
  g_array_append_val (models, model);
  g_mutex_unlock (&lock);

  return model;
}

static void
model_add_method (Model * self,
                  const gchar * name,
                  jmethodID id,
                  jint modifiers)
{
  GHashTable * members = self->members;
  gchar * key, type;
  const gchar * value;

  if (name[0] == '$')
    key = g_strdup_printf ("_%s", name);
  else
    key = g_strdup (name);

  type = (modifiers & kAccStatic) != 0 ? 's' : 'i';

  value = g_hash_table_lookup (members, key);
  if (value == NULL)
    g_hash_table_insert (members, key, g_strdup_printf ("m:%c0x%zx", type, id));
  else
    g_hash_table_insert (members, key, g_strdup_printf ("%s:%c0x%zx", value, type, id));
}

static void
model_add_field (Model * self,
                 const gchar * name,
                 jfieldID id,
                 jint modifiers)
{
  GHashTable * members = self->members;
  gchar * key, type;

  if (name[0] == '$')
    key = g_strdup_printf ("_%s", name);
  else
    key = g_strdup (name);
  while (g_hash_table_contains (members, key))
  {
    gchar * new_key = g_strdup_printf ("_%s", key);
    g_free (key);
    key = new_key;
  }

  type = (modifiers & kAccStatic) != 0 ? 's' : 'i';

  g_hash_table_insert (members, key, g_strdup_printf ("f:%c0x%zx", type, id));
}

static void
model_free (Model * model)
{
  g_hash_table_unref (model->members);

  g_free (model);
}

gboolean
model_has (Model * self,
           const gchar * member)
{
  return g_hash_table_contains (self->members, member);
}

const gchar *
model_find (Model * self,
            const gchar * member)
{
  return g_hash_table_lookup (self->members, member);
}

gchar *
model_list (Model * self)
{
  GString * result;
  GHashTableIter iter;
  guint i;
  const gchar * name;

  result = g_string_sized_new (128);

  g_string_append_c (result, '[');

  g_hash_table_iter_init (&iter, self->members);
  for (i = 0; g_hash_table_iter_next (&iter, (gpointer *) &name, NULL); i++)
  {
    if (i > 0)
      g_string_append_c (result, ',');

    g_string_append_c (result, '"');
    g_string_append (result, name);
    g_string_append_c (result, '"');
  }

  g_string_append_c (result, ']');

  return g_string_free (result, FALSE);
}

gchar *
enumerate_methods_art (const gchar * class_query,
                       const gchar * method_query,
                       jboolean include_signature,
                       jboolean ignore_case,
                       jboolean skip_system_classes)
{
  gchar * result;
  EnumerateMethodsContext ctx;
  ArtClassVisitor visitor;
  ArtClassVisitorVTable visitor_vtable = { NULL, };

  ctx.class_query = make_pattern_spec (class_query, ignore_case);
  ctx.method_query = make_pattern_spec (method_query, ignore_case);
  ctx.include_signature = include_signature;
  ctx.ignore_case = ignore_case;
  ctx.skip_system_classes = skip_system_classes;
  ctx.groups = g_hash_table_new_full (NULL, NULL, NULL, NULL);

  visitor.vtable = &visitor_vtable;
  visitor.user_data = &ctx;

  visitor_vtable.visit = collect_matching_class_methods;

  art_api.visit_classes (art_api.linker, &visitor);

  result = finalize_method_groups_to_json (ctx.groups);

  g_hash_table_unref (ctx.groups);
  g_pattern_spec_free (ctx.method_query);
  g_pattern_spec_free (ctx.class_query);

  return result;
}

static jboolean
collect_matching_class_methods (ArtClassVisitor * self,
                                ArtClass * klass)
{
  EnumerateMethodsContext * ctx = self->user_data;
  const char * descriptor;
  StdString descriptor_storage = { 0, };
  gchar * class_name = NULL;
  gchar * class_name_copy = NULL;
  const gchar * normalized_class_name;
  JsonBuilder * group;
  size_t class_name_length;
  GHashTable * seen_method_names;
  gpointer elements;
  guint n, i;

  if (ctx->skip_system_classes && klass->class_loader == 0)
    goto skip_class;

  descriptor = art_api.get_class_descriptor (klass, &descriptor_storage);
  if (descriptor[0] != 'L')
    goto skip_class;

  class_name = class_name_from_signature (descriptor);

  if (ctx->ignore_case)
  {
    class_name_copy = g_utf8_strdown (class_name, -1);
    normalized_class_name = class_name_copy;
  }
  else
  {
    normalized_class_name = class_name;
  }

  if (!g_pattern_match_string (ctx->class_query, normalized_class_name))
    goto skip_class;

  group = NULL;
  class_name_length = strlen (class_name);
  seen_method_names = ctx->include_signature ? NULL : g_hash_table_new_full (g_str_hash, g_str_equal, g_free, NULL);

  elements = read_art_array (klass, art_api.class_offset_methods, sizeof (gsize), NULL);
  n = *(guint16 *) ((gpointer) klass + art_api.class_offset_copied_methods_offset);
  for (i = 0; i != n; i++)
  {
    ArtMethod * method;
    guint32 access_flags;
    jboolean is_constructor;
    StdString method_name = { 0, };
    const gchar * bare_method_name;
    gchar * bare_method_name_copy = NULL;
    const gchar * normalized_method_name;
    gchar * normalized_method_name_copy = NULL;

    method = elements + (i * art_api.method_size);

    access_flags = *(guint32 *) ((gpointer) method + art_api.method_offset_access_flags);
    is_constructor = (access_flags & kAccConstructor) != 0;

    art_api.pretty_method (&method_name, method, ctx->include_signature);
    bare_method_name = std_string_c_str (&method_name);
    if (ctx->include_signature)
    {
      const gchar * return_type_end, * name_begin;
      GString * name;

      return_type_end = strchr (bare_method_name, ' ');
      name_begin = return_type_end + 1 + class_name_length + 1;
      if (is_constructor && g_str_has_prefix (name_begin, "<clinit>"))
        goto skip_method;

      name = g_string_sized_new (64);

      if (is_constructor)
      {
        g_string_append (name, "$init");
        g_string_append (name, strchr (name_begin, '>') + 1);
      }
      else
      {
        g_string_append (name, name_begin);
      }
      g_string_append (name, ": ");
      g_string_append_len (name, bare_method_name, return_type_end - bare_method_name);

      bare_method_name_copy = g_string_free (name, FALSE);
      bare_method_name = bare_method_name_copy;
    }
    else
    {
      const gchar * name_begin;

      name_begin = bare_method_name + class_name_length + 1;
      if (is_constructor && strcmp (name_begin, "<clinit>") == 0)
        goto skip_method;

      if (is_constructor)
        bare_method_name = "$init";
      else
        bare_method_name += class_name_length + 1;
    }

    if (seen_method_names != NULL && g_hash_table_contains (seen_method_names, bare_method_name))
      goto skip_method;

    if (ctx->ignore_case)
    {
      normalized_method_name_copy = g_utf8_strdown (bare_method_name, -1);
      normalized_method_name = normalized_method_name_copy;
    }
    else
    {
      normalized_method_name = bare_method_name;
    }

    if (!g_pattern_match_string (ctx->method_query, normalized_method_name))
      goto skip_method;

    if (group == NULL)
    {
      group = g_hash_table_lookup (ctx->groups, GUINT_TO_POINTER (klass->class_loader));
      if (group == NULL)
      {
        group = json_builder_new_immutable ();
        g_hash_table_insert (ctx->groups, GUINT_TO_POINTER (klass->class_loader), group);

        json_builder_begin_object (group);

        json_builder_set_member_name (group, "loader");
        json_builder_add_int_value (group, klass->class_loader);

        json_builder_set_member_name (group, "classes");
        json_builder_begin_array (group);
      }

      json_builder_begin_object (group);

      json_builder_set_member_name (group, "name");
      json_builder_add_string_value (group, class_name);

      json_builder_set_member_name (group, "methods");
      json_builder_begin_array (group);
    }

    json_builder_add_string_value (group, bare_method_name);

    if (seen_method_names != NULL)
      g_hash_table_add (seen_method_names, g_strdup (bare_method_name));

skip_method:
    g_free (normalized_method_name_copy);
    g_free (bare_method_name_copy);
    std_string_destroy (&method_name);
  }

  if (seen_method_names != NULL)
    g_hash_table_unref (seen_method_names);

  if (group == NULL)
    goto skip_class;

  json_builder_end_array (group);
  json_builder_end_object (group);

skip_class:
  g_free (class_name_copy);
  g_free (class_name);
  std_string_destroy (&descriptor_storage);

  return TRUE;
}

gchar *
enumerate_methods_jvm (const gchar * class_query,
                       const gchar * method_query,
                       jboolean include_signature,
                       jboolean ignore_case,
                       jboolean skip_system_classes,
                       JNIEnv * env)
{
  gchar * result;
  GPatternSpec * class_pattern, * method_pattern;
  GHashTable * groups;
  gpointer * ef = env->functions;
  jobject (* new_global_ref) (JNIEnv *, jobject) = ef[21];
  void (* delete_local_ref) (JNIEnv *, jobject) = ef[23];
  jboolean (* is_same_object) (JNIEnv *, jobject, jobject) = ef[24];
  jvmtiEnv * jvmti = java_api.jvmti;
  gpointer * jf = jvmti->functions - 1;
  jvmtiError (* deallocate) (jvmtiEnv *, void * mem) = jf[47];
  jvmtiError (* get_class_signature) (jvmtiEnv *, jclass, char **, char **) = jf[48];
  jvmtiError (* get_class_methods) (jvmtiEnv *, jclass, jint *, jmethodID **) = jf[52];
  jvmtiError (* get_class_loader) (jvmtiEnv *, jclass, jobject *) = jf[57];
  jvmtiError (* get_method_name) (jvmtiEnv *, jmethodID, char **, char **, char **) = jf[64];
  jvmtiError (* get_loaded_classes) (jvmtiEnv *, jint *, jclass **) = jf[78];
  jint class_count, class_index;
  jclass * classes;

  class_pattern = make_pattern_spec (class_query, ignore_case);
  method_pattern = make_pattern_spec (method_query, ignore_case);
  groups = g_hash_table_new_full (NULL, NULL, NULL, NULL);

  if (get_loaded_classes (jvmti, &class_count, &classes) != JVMTI_ERROR_NONE)
    goto emit_results;

  for (class_index = 0; class_index != class_count; class_index++)
  {
    jclass klass = classes[class_index];
    jobject loader = NULL;
    gboolean have_loader = FALSE;
    char * signature = NULL;
    gchar * class_name = NULL;
    gchar * class_name_copy = NULL;
    const gchar * normalized_class_name;
    jint method_count, method_index;
    jmethodID * methods = NULL;
    JsonBuilder * group = NULL;
    GHashTable * seen_method_names = NULL;

    if (skip_system_classes)
    {
      if (get_class_loader (jvmti, klass, &loader) != JVMTI_ERROR_NONE)
        goto skip_class;
      have_loader = TRUE;

      if (loader == NULL)
        goto skip_class;
    }

    if (get_class_signature (jvmti, klass, &signature, NULL) != JVMTI_ERROR_NONE)
      goto skip_class;

    class_name = class_name_from_signature (signature);

    if (ignore_case)
    {
      class_name_copy = g_utf8_strdown (class_name, -1);
      normalized_class_name = class_name_copy;
    }
    else
    {
      normalized_class_name = class_name;
    }

    if (!g_pattern_match_string (class_pattern, normalized_class_name))
      goto skip_class;

    if (get_class_methods (jvmti, klass, &method_count, &methods) != JVMTI_ERROR_NONE)
      goto skip_class;

    if (!include_signature)
      seen_method_names = g_hash_table_new_full (g_str_hash, g_str_equal, g_free, NULL);

    for (method_index = 0; method_index != method_count; method_index++)
    {
      jmethodID method = methods[method_index];
      const gchar * method_name;
      char * method_name_value = NULL;
      char * method_signature_value = NULL;
      gchar * method_name_copy = NULL;
      const gchar * normalized_method_name;
      gchar * normalized_method_name_copy = NULL;

      if (get_method_name (jvmti, method, &method_name_value, include_signature ? &method_signature_value : NULL, NULL) != JVMTI_ERROR_NONE)
        goto skip_method;
      method_name = method_name_value;

      if (method_name[0] == '<')
      {
        if (strcmp (method_name, "<init>") == 0)
          method_name = "$init";
        else if (strcmp (method_name, "<clinit>") == 0)
          goto skip_method;
      }

      if (include_signature)
      {
        method_name_copy = format_method_signature (method_name, method_signature_value);
        method_name = method_name_copy;
      }

      if (seen_method_names != NULL && g_hash_table_contains (seen_method_names, method_name))
        goto skip_method;

      if (ignore_case)
      {
        normalized_method_name_copy = g_utf8_strdown (method_name, -1);
        normalized_method_name = normalized_method_name_copy;
      }
      else
      {
        normalized_method_name = method_name;
      }

      if (!g_pattern_match_string (method_pattern, normalized_method_name))
        goto skip_method;

      if (group == NULL)
      {
        if (!have_loader && get_class_loader (jvmti, klass, &loader) != JVMTI_ERROR_NONE)
          goto skip_method;

        if (loader == NULL)
        {
          group = g_hash_table_lookup (groups, NULL);
        }
        else
        {
          GHashTableIter iter;
          jobject cur_loader;
          JsonBuilder * cur_group;

          g_hash_table_iter_init (&iter, groups);
          while (g_hash_table_iter_next (&iter, (gpointer *) &cur_loader, (gpointer *) &cur_group))
          {
            if (cur_loader != NULL && is_same_object (env, cur_loader, loader))
            {
              group = cur_group;
              break;
            }
          }
        }

        if (group == NULL)
        {
          jobject l;
          gchar * str;

          l = (loader != NULL) ? new_global_ref (env, loader) : NULL;

          group = json_builder_new_immutable ();
          g_hash_table_insert (groups, l, group);

          json_builder_begin_object (group);

          json_builder_set_member_name (group, "loader");
          str = g_strdup_printf ("0x%" G_GSIZE_MODIFIER "x", GPOINTER_TO_SIZE (l));
          json_builder_add_string_value (group, str);
          g_free (str);

          json_builder_set_member_name (group, "classes");
          json_builder_begin_array (group);
        }

        json_builder_begin_object (group);

        json_builder_set_member_name (group, "name");
        json_builder_add_string_value (group, class_name);

        json_builder_set_member_name (group, "methods");
        json_builder_begin_array (group);
      }

      json_builder_add_string_value (group, method_name);

      if (seen_method_names != NULL)
        g_hash_table_add (seen_method_names, g_strdup (method_name));

skip_method:
      g_free (normalized_method_name_copy);
      g_free (method_name_copy);
      deallocate (jvmti, method_signature_value);
      deallocate (jvmti, method_name_value);
    }

skip_class:
    if (group != NULL)
    {
      json_builder_end_array (group);
      json_builder_end_object (group);
    }

    if (seen_method_names != NULL)
      g_hash_table_unref (seen_method_names);

    deallocate (jvmti, methods);

    g_free (class_name_copy);
    g_free (class_name);
    deallocate (jvmti, signature);

    if (loader != NULL)
      delete_local_ref (env, loader);

    delete_local_ref (env, klass);
  }

  deallocate (jvmti, classes);

emit_results:
  result = finalize_method_groups_to_json (groups);

  g_hash_table_unref (groups);
  g_pattern_spec_free (method_pattern);
  g_pattern_spec_free (class_pattern);

  return result;
}

static gchar *
finalize_method_groups_to_json (GHashTable * groups)
{
  GString * result;
  GHashTableIter iter;
  guint i;
  JsonBuilder * group;

  result = g_string_sized_new (1024);

  g_string_append_c (result, '[');

  g_hash_table_iter_init (&iter, groups);
  for (i = 0; g_hash_table_iter_next (&iter, NULL, (gpointer *) &group); i++)
  {
    JsonNode * root;
    gchar * json;

    if (i > 0)
      g_string_append_c (result, ',');

    json_builder_end_array (group);
    json_builder_end_object (group);

    root = json_builder_get_root (group);
    json = json_to_string (root, FALSE);
    g_string_append (result, json);
    g_free (json);
    json_node_unref (root);

    g_object_unref (group);
  }

  g_string_append_c (result, ']');

  return g_string_free (result, FALSE);
}

static GPatternSpec *
make_pattern_spec (const gchar * pattern,
                   jboolean ignore_case)
{
  GPatternSpec * spec;

  if (ignore_case)
  {
    gchar * str = g_utf8_strdown (pattern, -1);
    spec = g_pattern_spec_new (str);
    g_free (str);
  }
  else
  {
    spec = g_pattern_spec_new (pattern);
  }

  return spec;
}

static gchar *
class_name_from_signature (const gchar * descriptor)
{
  gchar * result, * c;

  result = g_strdup (descriptor + 1);

  for (c = result; *c != '\\0'; c++)
  {
    if (*c == '/')
      *c = '.';
  }

  c[-1] = '\\0';

  return result;
}

static gchar *
format_method_signature (const gchar * name,
                         const gchar * signature)
{
  GString * sig;
  const gchar * cursor;
  gint arg_index;

  sig = g_string_sized_new (128);

  g_string_append (sig, name);

  cursor = signature;
  arg_index = -1;
  while (TRUE)
  {
    const gchar c = *cursor;

    if (c == '(')
    {
      g_string_append_c (sig, c);
      cursor++;
      arg_index = 0;
    }
    else if (c == ')')
    {
      g_string_append_c (sig, c);
      cursor++;
      break;
    }
    else
    {
      if (arg_index >= 1)
        g_string_append (sig, ", ");

      append_type (sig, &cursor);

      if (arg_index != -1)
        arg_index++;
    }
  }

  g_string_append (sig, ": ");
  append_type (sig, &cursor);

  return g_string_free (sig, FALSE);
}

static void
append_type (GString * output,
             const gchar ** type)
{
  const gchar * cursor = *type;

  switch (*cursor)
  {
    case 'Z':
      g_string_append (output, "boolean");
      cursor++;
      break;
    case 'B':
      g_string_append (output, "byte");
      cursor++;
      break;
    case 'C':
      g_string_append (output, "char");
      cursor++;
      break;
    case 'S':
      g_string_append (output, "short");
      cursor++;
      break;
    case 'I':
      g_string_append (output, "int");
      cursor++;
      break;
    case 'J':
      g_string_append (output, "long");
      cursor++;
      break;
    case 'F':
      g_string_append (output, "float");
      cursor++;
      break;
    case 'D':
      g_string_append (output, "double");
      cursor++;
      break;
    case 'V':
      g_string_append (output, "void");
      cursor++;
      break;
    case 'L':
    {
      gchar ch;

      cursor++;
      for (; (ch = *cursor) != ';'; cursor++)
      {
        g_string_append_c (output, (ch != '/') ? ch : '.');
      }
      cursor++;

      break;
    }
    case '[':
      *type = cursor + 1;
      append_type (output, type);
      g_string_append (output, "[]");
      return;
    default:
      g_string_append (output, "BUG");
      cursor++;
  }

  *type = cursor;
}

void
dealloc (gpointer mem)
{
  g_free (mem);
}

static gpointer
read_art_array (gpointer object_base,
                guint field_offset,
                guint length_size,
                guint * length)
{
  gpointer result, header;
  guint n;

  header = GSIZE_TO_POINTER (*(guint64 *) (object_base + field_offset));
  if (header != NULL)
  {
    result = header + length_size;
    if (length_size == sizeof (guint32))
      n = *(guint32 *) header;
    else
      n = *(guint64 *) header;
  }
  else
  {
    result = NULL;
    n = 0;
  }

  if (length != NULL)
    *length = n;

  return result;
}

static void
std_string_destroy (StdString * str)
{
  if ((str->l.capacity & 1) != 0)
    art_api.free (str->l.data);
}

static gchar *
std_string_c_str (StdString * self)
{
  if ((self->l.capacity & 1) != 0)
    return self->l.data;

  return self->s.data;
}
`, On = /(.+)!([^/]+)\/?([isu]+)?/;
  let Fn = null, Dn = null;
  class zn {
    static build(e2, t2) {
      return Vn(t2), Dn(e2, t2, (n2) => new zn(Fn.new(e2, n2, t2)));
    }
    static enumerateMethods(e2, t2, n2) {
      Vn(n2);
      const r2 = e2.match(On);
      if (null === r2) throw new Error("Invalid query; format is: class!method -- see documentation of Java.enumerateMethods(query) for details");
      const o2 = Memory.allocUtf8String(r2[1]), i2 = Memory.allocUtf8String(r2[2]);
      let a2 = false, s2 = false, l2 = false;
      const c2 = r2[3];
      let d2;
      if (void 0 !== c2 && (a2 = -1 !== c2.indexOf("s"), s2 = -1 !== c2.indexOf("i"), l2 = -1 !== c2.indexOf("u")), null !== t2.jvmti) {
        const e3 = Fn.enumerateMethodsJvm(o2, i2, Jn(a2), Jn(s2), Jn(l2), n2);
        try {
          d2 = JSON.parse(e3.readUtf8String()).map((e4) => {
            const t3 = ptr(e4.loader);
            return e4.loader = t3.isNull() ? null : t3, e4;
          });
        } finally {
          Fn.dealloc(e3);
        }
      } else rt(n2.vm, n2, (e3) => {
        const n3 = Fn.enumerateMethodsArt(o2, i2, Jn(a2), Jn(s2), Jn(l2));
        try {
          const r3 = t2["art::JavaVMExt::AddGlobalRef"], { vm: o3 } = t2;
          d2 = JSON.parse(n3.readUtf8String()).map((t3) => {
            const n4 = t3.loader;
            return t3.loader = 0 !== n4 ? r3(o3, e3, ptr(n4)) : null, t3;
          });
        } finally {
          Fn.dealloc(n3);
        }
      });
      return d2;
    }
    constructor(e2) {
      this.handle = e2;
    }
    has(e2) {
      return 0 !== Fn.has(this.handle, Memory.allocUtf8String(e2));
    }
    find(e2) {
      return Fn.find(this.handle, Memory.allocUtf8String(e2)).readUtf8String();
    }
    list() {
      const e2 = Fn.list(this.handle);
      try {
        return JSON.parse(e2.readUtf8String());
      } finally {
        Fn.dealloc(e2);
      }
    }
  }
  function Vn(e2) {
    null === Fn && (Fn = function(e3) {
      const t2 = Fe(), { jvmti: n2 = null } = t2, { pointerSize: r2 } = Process, o2 = 8, i2 = r2, a2 = 7 * r2, s2 = 40 + 5 * r2, l2 = o2 + i2 + a2 + s2, c2 = Memory.alloc(l2), d2 = c2.add(o2), u2 = d2.add(i2), { getDeclaredMethods: h2, getDeclaredFields: p2 } = e3.javaLangClass(), f2 = e3.javaLangReflectMethod(), _2 = e3.javaLangReflectField();
      let m2 = u2;
      [null !== n2 ? n2 : NULL, h2, p2, f2.getName, f2.getModifiers, _2.getName, _2.getModifiers].forEach((e4) => {
        m2 = m2.writePointer(e4).add(r2);
      });
      const g2 = u2.add(a2), { vm: b2 } = e3;
      if ("art" === t2.flavor) {
        let e4;
        if (null !== n2) e4 = [0, 0, 0, 0];
        else {
          const t3 = He(b2).offset;
          e4 = [t3.ifields, t3.methods, t3.sfields, t3.copiedMethodsOffset];
        }
        const o3 = he(b2), i3 = qe();
        let a3 = g2;
        [1, ...e4, o3.size, o3.offset.accessFlags, i3.size, i3.offset.accessFlags, 4294967295].forEach((e5) => {
          a3 = a3.writeUInt(e5).add(4);
        }), [t2.artClassLinker.address, t2["art::ClassLinker::VisitClasses"], t2["art::mirror::Class::GetDescriptor"], t2["art::ArtMethod::PrettyMethod"], Process.getModuleByName("libc.so").getExportByName("free")].forEach((e5, t3) => {
          void 0 === e5 && (e5 = NULL), a3 = a3.writePointer(e5).add(r2);
        });
      }
      const y2 = new CModule(Un, { lock: c2, models: d2, java_api: u2, art_api: g2 }), v2 = { exceptions: "propagate" }, w2 = { exceptions: "propagate", scheduling: "exclusive" };
      return { handle: y2, new: new NativeFunction(y2.model_new, "pointer", ["pointer", "pointer", "pointer"], v2), has: new NativeFunction(y2.model_has, "bool", ["pointer", "pointer"], w2), find: new NativeFunction(y2.model_find, "pointer", ["pointer", "pointer"], w2), list: new NativeFunction(y2.model_list, "pointer", ["pointer"], w2), enumerateMethodsArt: new NativeFunction(y2.enumerate_methods_art, "pointer", ["pointer", "pointer", "bool", "bool", "bool"], v2), enumerateMethodsJvm: new NativeFunction(y2.enumerate_methods_jvm, "pointer", ["pointer", "pointer", "bool", "bool", "bool", "pointer"], v2), dealloc: new NativeFunction(y2.dealloc, "void", ["pointer"], w2) };
    }(e2), Dn = function(e3, t2) {
      const n2 = Fe();
      if ("art" !== n2.flavor) return $n;
      const r2 = n2["art::JavaVMExt::DecodeGlobal"];
      return function(e4, n3, o2) {
        let i2;
        return rt(t2, n3, (n4) => {
          const a2 = r2(t2, n4, e4);
          i2 = o2(a2);
        }), i2;
      };
    }(0, e2.vm));
  }
  function $n(e2, t2, n2) {
    return n2(NULL);
  }
  function Jn(e2) {
    return e2 ? 1 : 0;
  }
  class Bn {
    constructor(e2, t2) {
      this.items = /* @__PURE__ */ new Map(), this.capacity = e2, this.destroy = t2;
    }
    dispose(e2) {
      const { items: t2, destroy: n2 } = this;
      t2.forEach((t3) => {
        n2(t3, e2);
      }), t2.clear();
    }
    get(e2) {
      const { items: t2 } = this, n2 = t2.get(e2);
      return void 0 !== n2 && (t2.delete(e2), t2.set(e2, n2)), n2;
    }
    set(e2, t2, n2) {
      const { items: r2 } = this, o2 = r2.get(e2);
      if (void 0 !== o2) r2.delete(e2), this.destroy(o2, n2);
      else if (r2.size === this.capacity) {
        const e3 = r2.keys().next().value, t3 = r2.get(e3);
        r2.delete(e3), this.destroy(t3, n2);
      }
      r2.set(e2, t2);
    }
  }
  const Gn = [], Zn = [], Hn = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
  for (let e2 = 0, t2 = 64; e2 < t2; ++e2) Gn[e2] = Hn[e2], Zn[Hn.charCodeAt(e2)] = e2;
  function qn(e2) {
    const t2 = function(e3) {
      const t3 = e3.length;
      if (t3 % 4 > 0) throw new Error("Invalid string. Length must be a multiple of 4");
      let n3 = e3.indexOf("=");
      return -1 === n3 && (n3 = t3), [n3, n3 === t3 ? 0 : 4 - n3 % 4];
    }(e2), n2 = t2[0], r2 = t2[1], o2 = new Uint8Array(function(e3, t3, n3) {
      return 3 * (t3 + n3) / 4 - n3;
    }(0, n2, r2));
    let i2 = 0;
    const a2 = r2 > 0 ? n2 - 4 : n2;
    let s2;
    for (s2 = 0; s2 < a2; s2 += 4) {
      const t3 = Zn[e2.charCodeAt(s2)] << 18 | Zn[e2.charCodeAt(s2 + 1)] << 12 | Zn[e2.charCodeAt(s2 + 2)] << 6 | Zn[e2.charCodeAt(s2 + 3)];
      o2[i2++] = t3 >> 16 & 255, o2[i2++] = t3 >> 8 & 255, o2[i2++] = 255 & t3;
    }
    if (2 === r2) {
      const t3 = Zn[e2.charCodeAt(s2)] << 2 | Zn[e2.charCodeAt(s2 + 1)] >> 4;
      o2[i2++] = 255 & t3;
    }
    if (1 === r2) {
      const t3 = Zn[e2.charCodeAt(s2)] << 10 | Zn[e2.charCodeAt(s2 + 1)] << 4 | Zn[e2.charCodeAt(s2 + 2)] >> 2;
      o2[i2++] = t3 >> 8 & 255, o2[i2++] = 255 & t3;
    }
    return o2;
  }
  function Wn(e2) {
    return Gn[e2 >> 18 & 63] + Gn[e2 >> 12 & 63] + Gn[e2 >> 6 & 63] + Gn[63 & e2];
  }
  function Kn(e2, t2, n2) {
    const r2 = [];
    for (let o2 = t2; o2 < n2; o2 += 3) {
      const t3 = (e2[o2] << 16 & 16711680) + (e2[o2 + 1] << 8 & 65280) + (255 & e2[o2 + 2]);
      r2.push(Wn(t3));
    }
    return r2.join("");
  }
  function Qn(e2) {
    const t2 = e2.length, n2 = t2 % 3, r2 = [], o2 = 16383;
    for (let i2 = 0, a2 = t2 - n2; i2 < a2; i2 += o2) r2.push(Kn(e2, i2, i2 + o2 > a2 ? a2 : i2 + o2));
    if (1 === n2) {
      const n3 = e2[t2 - 1];
      r2.push(Gn[n3 >> 2] + Gn[n3 << 4 & 63] + "==");
    } else if (2 === n2) {
      const n3 = (e2[t2 - 2] << 8) + e2[t2 - 1];
      r2.push(Gn[n3 >> 10] + Gn[n3 >> 4 & 63] + Gn[n3 << 2 & 63] + "=");
    }
    return r2.join("");
  }
  function Xn(e2, t2, n2, r2, o2) {
    let i2, a2;
    const s2 = 8 * o2 - r2 - 1, l2 = (1 << s2) - 1, c2 = l2 >> 1;
    let d2 = -7, u2 = n2 ? o2 - 1 : 0;
    const h2 = n2 ? -1 : 1;
    let p2 = e2[t2 + u2];
    for (u2 += h2, i2 = p2 & (1 << -d2) - 1, p2 >>= -d2, d2 += s2; d2 > 0; ) i2 = 256 * i2 + e2[t2 + u2], u2 += h2, d2 -= 8;
    for (a2 = i2 & (1 << -d2) - 1, i2 >>= -d2, d2 += r2; d2 > 0; ) a2 = 256 * a2 + e2[t2 + u2], u2 += h2, d2 -= 8;
    if (0 === i2) i2 = 1 - c2;
    else {
      if (i2 === l2) return a2 ? NaN : 1 / 0 * (p2 ? -1 : 1);
      a2 += Math.pow(2, r2), i2 -= c2;
    }
    return (p2 ? -1 : 1) * a2 * Math.pow(2, i2 - r2);
  }
  function Yn(e2, t2, n2, r2, o2, i2) {
    let a2, s2, l2, c2 = 8 * i2 - o2 - 1;
    const d2 = (1 << c2) - 1, u2 = d2 >> 1, h2 = 23 === o2 ? Math.pow(2, -24) - Math.pow(2, -77) : 0;
    let p2 = r2 ? 0 : i2 - 1;
    const f2 = r2 ? 1 : -1, _2 = t2 < 0 || 0 === t2 && 1 / t2 < 0 ? 1 : 0;
    for (t2 = Math.abs(t2), isNaN(t2) || t2 === 1 / 0 ? (s2 = isNaN(t2) ? 1 : 0, a2 = d2) : (a2 = Math.floor(Math.log(t2) / Math.LN2), t2 * (l2 = Math.pow(2, -a2)) < 1 && (a2--, l2 *= 2), (t2 += a2 + u2 >= 1 ? h2 / l2 : h2 * Math.pow(2, 1 - u2)) * l2 >= 2 && (a2++, l2 /= 2), a2 + u2 >= d2 ? (s2 = 0, a2 = d2) : a2 + u2 >= 1 ? (s2 = (t2 * l2 - 1) * Math.pow(2, o2), a2 += u2) : (s2 = t2 * Math.pow(2, u2 - 1) * Math.pow(2, o2), a2 = 0)); o2 >= 8; ) e2[n2 + p2] = 255 & s2, p2 += f2, s2 /= 256, o2 -= 8;
    for (a2 = a2 << o2 | s2, c2 += o2; c2 > 0; ) e2[n2 + p2] = 255 & a2, p2 += f2, a2 /= 256, c2 -= 8;
    e2[n2 + p2 - f2] |= 128 * _2;
  }
  Zn["-".charCodeAt(0)] = 62, Zn["_".charCodeAt(0)] = 63;
  const er = 50, tr = 2147483647;
  function nr(e2) {
    if (e2 > tr) throw new RangeError('The value "' + e2 + '" is invalid for option "size"');
    const t2 = new Uint8Array(e2);
    return Object.setPrototypeOf(t2, rr.prototype), t2;
  }
  function rr(e2, t2, n2) {
    if ("number" == typeof e2) {
      if ("string" == typeof t2) throw new TypeError('The "string" argument must be of type string. Received type number');
      return ar(e2);
    }
    return or(e2, t2, n2);
  }
  function or(e2, t2, n2) {
    if ("string" == typeof e2) return function(e3, t3) {
      "string" == typeof t3 && "" !== t3 || (t3 = "utf8");
      if (!rr.isEncoding(t3)) throw new TypeError("Unknown encoding: " + t3);
      const n3 = 0 | dr(e3, t3);
      let r3 = nr(n3);
      const o3 = r3.write(e3, t3);
      o3 !== n3 && (r3 = r3.slice(0, o3));
      return r3;
    }(e2, t2);
    if (ArrayBuffer.isView(e2)) return function(e3) {
      if (e3 instanceof Uint8Array) {
        const t3 = new Uint8Array(e3);
        return lr(t3.buffer, t3.byteOffset, t3.byteLength);
      }
      return sr(e3);
    }(e2);
    if (null == e2) throw new TypeError("The first argument must be one of type string, Buffer, ArrayBuffer, Array, or Array-like Object. Received type " + typeof e2);
    if (e2 instanceof ArrayBuffer || e2 && e2.buffer instanceof ArrayBuffer) return lr(e2, t2, n2);
    if (e2 instanceof SharedArrayBuffer || e2 && e2.buffer instanceof SharedArrayBuffer) return lr(e2, t2, n2);
    if ("number" == typeof e2) throw new TypeError('The "value" argument must not be of type number. Received type number');
    const r2 = e2.valueOf && e2.valueOf();
    if (null != r2 && r2 !== e2) return rr.from(r2, t2, n2);
    const o2 = function(e3) {
      if (rr.isBuffer(e3)) {
        const t3 = 0 | cr(e3.length), n3 = nr(t3);
        return 0 === n3.length || e3.copy(n3, 0, 0, t3), n3;
      }
      if (void 0 !== e3.length) return "number" != typeof e3.length || Number.isNaN(e3.length) ? nr(0) : sr(e3);
      if ("Buffer" === e3.type && Array.isArray(e3.data)) return sr(e3.data);
    }(e2);
    if (o2) return o2;
    if ("undefined" != typeof Symbol && null != Symbol.toPrimitive && "function" == typeof e2[Symbol.toPrimitive]) return rr.from(e2[Symbol.toPrimitive]("string"), t2, n2);
    throw new TypeError("The first argument must be one of type string, Buffer, ArrayBuffer, Array, or Array-like Object. Received type " + typeof e2);
  }
  function ir(e2) {
    if ("number" != typeof e2) throw new TypeError('"size" argument must be of type number');
    if (e2 < 0) throw new RangeError('The value "' + e2 + '" is invalid for option "size"');
  }
  function ar(e2) {
    return ir(e2), nr(e2 < 0 ? 0 : 0 | cr(e2));
  }
  function sr(e2) {
    const t2 = e2.length < 0 ? 0 : 0 | cr(e2.length), n2 = nr(t2);
    for (let r2 = 0; r2 < t2; r2 += 1) n2[r2] = 255 & e2[r2];
    return n2;
  }
  function lr(e2, t2, n2) {
    if (t2 < 0 || e2.byteLength < t2) throw new RangeError('"offset" is outside of buffer bounds');
    if (e2.byteLength < t2 + (n2 || 0)) throw new RangeError('"length" is outside of buffer bounds');
    let r2;
    return r2 = void 0 === t2 && void 0 === n2 ? new Uint8Array(e2) : void 0 === n2 ? new Uint8Array(e2, t2) : new Uint8Array(e2, t2, n2), Object.setPrototypeOf(r2, rr.prototype), r2;
  }
  function cr(e2) {
    if (e2 >= tr) throw new RangeError("Attempt to allocate Buffer larger than maximum size: 0x" + tr.toString(16) + " bytes");
    return 0 | e2;
  }
  function dr(e2, t2) {
    if (rr.isBuffer(e2)) return e2.length;
    if (ArrayBuffer.isView(e2) || e2 instanceof ArrayBuffer) return e2.byteLength;
    if ("string" != typeof e2) throw new TypeError('The "string" argument must be one of type string, Buffer, or ArrayBuffer. Received type ' + typeof e2);
    const n2 = e2.length, r2 = arguments.length > 2 && true === arguments[2];
    if (!r2 && 0 === n2) return 0;
    let o2 = false;
    for (; ; ) switch (t2) {
      case "ascii":
      case "latin1":
      case "binary":
        return n2;
      case "utf8":
      case "utf-8":
        return Vr(e2).length;
      case "ucs2":
      case "ucs-2":
      case "utf16le":
      case "utf-16le":
        return 2 * n2;
      case "hex":
        return n2 >>> 1;
      case "base64":
        return $r(e2).length;
      default:
        if (o2) return r2 ? -1 : Vr(e2).length;
        t2 = ("" + t2).toLowerCase(), o2 = true;
    }
  }
  function ur(e2, t2, n2) {
    let r2 = false;
    if ((void 0 === t2 || t2 < 0) && (t2 = 0), t2 > this.length) return "";
    if ((void 0 === n2 || n2 > this.length) && (n2 = this.length), n2 <= 0) return "";
    if ((n2 >>>= 0) <= (t2 >>>= 0)) return "";
    for (e2 || (e2 = "utf8"); ; ) switch (e2) {
      case "hex":
        return Lr(this, t2, n2);
      case "utf8":
      case "utf-8":
        return wr(this, t2, n2);
      case "ascii":
        return Sr(this, t2, n2);
      case "latin1":
      case "binary":
        return Nr(this, t2, n2);
      case "base64":
        return vr(this, t2, n2);
      case "ucs2":
      case "ucs-2":
      case "utf16le":
      case "utf-16le":
        return kr(this, t2, n2);
      default:
        if (r2) throw new TypeError("Unknown encoding: " + e2);
        e2 = (e2 + "").toLowerCase(), r2 = true;
    }
  }
  function hr(e2, t2, n2) {
    const r2 = e2[t2];
    e2[t2] = e2[n2], e2[n2] = r2;
  }
  function pr(e2, t2, n2, r2, o2) {
    if (0 === e2.length) return -1;
    if ("string" == typeof n2 ? (r2 = n2, n2 = 0) : n2 > 2147483647 ? n2 = 2147483647 : n2 < -2147483648 && (n2 = -2147483648), n2 = +n2, Number.isNaN(n2) && (n2 = o2 ? 0 : e2.length - 1), n2 < 0 && (n2 = e2.length + n2), n2 >= e2.length) {
      if (o2) return -1;
      n2 = e2.length - 1;
    } else if (n2 < 0) {
      if (!o2) return -1;
      n2 = 0;
    }
    if ("string" == typeof t2 && (t2 = rr.from(t2, r2)), rr.isBuffer(t2)) return 0 === t2.length ? -1 : fr(e2, t2, n2, r2, o2);
    if ("number" == typeof t2) return t2 &= 255, "function" == typeof Uint8Array.prototype.indexOf ? o2 ? Uint8Array.prototype.indexOf.call(e2, t2, n2) : Uint8Array.prototype.lastIndexOf.call(e2, t2, n2) : fr(e2, [t2], n2, r2, o2);
    throw new TypeError("val must be string, number or Buffer");
  }
  function fr(e2, t2, n2, r2, o2) {
    let i2, a2 = 1, s2 = e2.length, l2 = t2.length;
    if (void 0 !== r2 && ("ucs2" === (r2 = String(r2).toLowerCase()) || "ucs-2" === r2 || "utf16le" === r2 || "utf-16le" === r2)) {
      if (e2.length < 2 || t2.length < 2) return -1;
      a2 = 2, s2 /= 2, l2 /= 2, n2 /= 2;
    }
    function c2(e3, t3) {
      return 1 === a2 ? e3[t3] : e3.readUInt16BE(t3 * a2);
    }
    if (o2) {
      let r3 = -1;
      for (i2 = n2; i2 < s2; i2++) if (c2(e2, i2) === c2(t2, -1 === r3 ? 0 : i2 - r3)) {
        if (-1 === r3 && (r3 = i2), i2 - r3 + 1 === l2) return r3 * a2;
      } else -1 !== r3 && (i2 -= i2 - r3), r3 = -1;
    } else for (n2 + l2 > s2 && (n2 = s2 - l2), i2 = n2; i2 >= 0; i2--) {
      let n3 = true;
      for (let r3 = 0; r3 < l2; r3++) if (c2(e2, i2 + r3) !== c2(t2, r3)) {
        n3 = false;
        break;
      }
      if (n3) return i2;
    }
    return -1;
  }
  function _r(e2, t2, n2, r2) {
    n2 = Number(n2) || 0;
    const o2 = e2.length - n2;
    r2 ? (r2 = Number(r2)) > o2 && (r2 = o2) : r2 = o2;
    const i2 = t2.length;
    let a2;
    for (r2 > i2 / 2 && (r2 = i2 / 2), a2 = 0; a2 < r2; ++a2) {
      const r3 = parseInt(t2.substr(2 * a2, 2), 16);
      if (Number.isNaN(r3)) return a2;
      e2[n2 + a2] = r3;
    }
    return a2;
  }
  function mr(e2, t2, n2, r2) {
    return Jr(Vr(t2, e2.length - n2), e2, n2, r2);
  }
  function gr(e2, t2, n2, r2) {
    return Jr(function(e3) {
      const t3 = [];
      for (let n3 = 0; n3 < e3.length; ++n3) t3.push(255 & e3.charCodeAt(n3));
      return t3;
    }(t2), e2, n2, r2);
  }
  function br(e2, t2, n2, r2) {
    return Jr($r(t2), e2, n2, r2);
  }
  function yr(e2, t2, n2, r2) {
    return Jr(function(e3, t3) {
      let n3, r3, o2;
      const i2 = [];
      for (let a2 = 0; a2 < e3.length && !((t3 -= 2) < 0); ++a2) n3 = e3.charCodeAt(a2), r3 = n3 >> 8, o2 = n3 % 256, i2.push(o2), i2.push(r3);
      return i2;
    }(t2, e2.length - n2), e2, n2, r2);
  }
  function vr(e2, t2, n2) {
    return 0 === t2 && n2 === e2.length ? Qn(e2) : Qn(e2.slice(t2, n2));
  }
  function wr(e2, t2, n2) {
    n2 = Math.min(e2.length, n2);
    const r2 = [];
    let o2 = t2;
    for (; o2 < n2; ) {
      const t3 = e2[o2];
      let i2 = null, a2 = t3 > 239 ? 4 : t3 > 223 ? 3 : t3 > 191 ? 2 : 1;
      if (o2 + a2 <= n2) {
        let n3, r3, s2, l2;
        switch (a2) {
          case 1:
            t3 < 128 && (i2 = t3);
            break;
          case 2:
            n3 = e2[o2 + 1], 128 == (192 & n3) && (l2 = (31 & t3) << 6 | 63 & n3, l2 > 127 && (i2 = l2));
            break;
          case 3:
            n3 = e2[o2 + 1], r3 = e2[o2 + 2], 128 == (192 & n3) && 128 == (192 & r3) && (l2 = (15 & t3) << 12 | (63 & n3) << 6 | 63 & r3, l2 > 2047 && (l2 < 55296 || l2 > 57343) && (i2 = l2));
            break;
          case 4:
            n3 = e2[o2 + 1], r3 = e2[o2 + 2], s2 = e2[o2 + 3], 128 == (192 & n3) && 128 == (192 & r3) && 128 == (192 & s2) && (l2 = (15 & t3) << 18 | (63 & n3) << 12 | (63 & r3) << 6 | 63 & s2, l2 > 65535 && l2 < 1114112 && (i2 = l2));
        }
      }
      null === i2 ? (i2 = 65533, a2 = 1) : i2 > 65535 && (i2 -= 65536, r2.push(i2 >>> 10 & 1023 | 55296), i2 = 56320 | 1023 & i2), r2.push(i2), o2 += a2;
    }
    return function(e3) {
      const t3 = e3.length;
      if (t3 <= Er) return String.fromCharCode.apply(String, e3);
      let n3 = "", r3 = 0;
      for (; r3 < t3; ) n3 += String.fromCharCode.apply(String, e3.slice(r3, r3 += Er));
      return n3;
    }(r2);
  }
  rr.TYPED_ARRAY_SUPPORT = true, Object.defineProperty(rr.prototype, "parent", { enumerable: true, get: function() {
    if (rr.isBuffer(this)) return this.buffer;
  } }), Object.defineProperty(rr.prototype, "offset", { enumerable: true, get: function() {
    if (rr.isBuffer(this)) return this.byteOffset;
  } }), rr.poolSize = 8192, rr.from = function(e2, t2, n2) {
    return or(e2, t2, n2);
  }, Object.setPrototypeOf(rr.prototype, Uint8Array.prototype), Object.setPrototypeOf(rr, Uint8Array), rr.alloc = function(e2, t2, n2) {
    return function(e3, t3, n3) {
      return ir(e3), e3 <= 0 ? nr(e3) : void 0 !== t3 ? "string" == typeof n3 ? nr(e3).fill(t3, n3) : nr(e3).fill(t3) : nr(e3);
    }(e2, t2, n2);
  }, rr.allocUnsafe = function(e2) {
    return ar(e2);
  }, rr.allocUnsafeSlow = function(e2) {
    return ar(e2);
  }, rr.isBuffer = function(e2) {
    return null != e2 && true === e2._isBuffer && e2 !== rr.prototype;
  }, rr.compare = function(e2, t2) {
    if (e2 instanceof Uint8Array && (e2 = rr.from(e2, e2.offset, e2.byteLength)), t2 instanceof Uint8Array && (t2 = rr.from(t2, t2.offset, t2.byteLength)), !rr.isBuffer(e2) || !rr.isBuffer(t2)) throw new TypeError('The "buf1", "buf2" arguments must be one of type Buffer or Uint8Array');
    if (e2 === t2) return 0;
    let n2 = e2.length, r2 = t2.length;
    for (let o2 = 0, i2 = Math.min(n2, r2); o2 < i2; ++o2) if (e2[o2] !== t2[o2]) {
      n2 = e2[o2], r2 = t2[o2];
      break;
    }
    return n2 < r2 ? -1 : r2 < n2 ? 1 : 0;
  }, rr.isEncoding = function(e2) {
    switch (String(e2).toLowerCase()) {
      case "hex":
      case "utf8":
      case "utf-8":
      case "ascii":
      case "latin1":
      case "binary":
      case "base64":
      case "ucs2":
      case "ucs-2":
      case "utf16le":
      case "utf-16le":
        return true;
      default:
        return false;
    }
  }, rr.concat = function(e2, t2) {
    if (!Array.isArray(e2)) throw new TypeError('"list" argument must be an Array of Buffers');
    if (0 === e2.length) return rr.alloc(0);
    let n2;
    if (void 0 === t2) for (t2 = 0, n2 = 0; n2 < e2.length; ++n2) t2 += e2[n2].length;
    const r2 = rr.allocUnsafe(t2);
    let o2 = 0;
    for (n2 = 0; n2 < e2.length; ++n2) {
      let t3 = e2[n2];
      if (t3 instanceof Uint8Array) o2 + t3.length > r2.length ? (rr.isBuffer(t3) || (t3 = rr.from(t3.buffer, t3.byteOffset, t3.byteLength)), t3.copy(r2, o2)) : Uint8Array.prototype.set.call(r2, t3, o2);
      else {
        if (!rr.isBuffer(t3)) throw new TypeError('"list" argument must be an Array of Buffers');
        t3.copy(r2, o2);
      }
      o2 += t3.length;
    }
    return r2;
  }, rr.byteLength = dr, rr.prototype._isBuffer = true, rr.prototype.swap16 = function() {
    const e2 = this.length;
    if (e2 % 2 != 0) throw new RangeError("Buffer size must be a multiple of 16-bits");
    for (let t2 = 0; t2 < e2; t2 += 2) hr(this, t2, t2 + 1);
    return this;
  }, rr.prototype.swap32 = function() {
    const e2 = this.length;
    if (e2 % 4 != 0) throw new RangeError("Buffer size must be a multiple of 32-bits");
    for (let t2 = 0; t2 < e2; t2 += 4) hr(this, t2, t2 + 3), hr(this, t2 + 1, t2 + 2);
    return this;
  }, rr.prototype.swap64 = function() {
    const e2 = this.length;
    if (e2 % 8 != 0) throw new RangeError("Buffer size must be a multiple of 64-bits");
    for (let t2 = 0; t2 < e2; t2 += 8) hr(this, t2, t2 + 7), hr(this, t2 + 1, t2 + 6), hr(this, t2 + 2, t2 + 5), hr(this, t2 + 3, t2 + 4);
    return this;
  }, rr.prototype.toString = function() {
    const e2 = this.length;
    return 0 === e2 ? "" : 0 === arguments.length ? wr(this, 0, e2) : ur.apply(this, arguments);
  }, rr.prototype.toLocaleString = rr.prototype.toString, rr.prototype.equals = function(e2) {
    if (!rr.isBuffer(e2)) throw new TypeError("Argument must be a Buffer");
    return this === e2 || 0 === rr.compare(this, e2);
  }, rr.prototype.inspect = function() {
    let e2 = "";
    const t2 = er;
    return e2 = this.toString("hex", 0, t2).replace(/(.{2})/g, "$1 ").trim(), this.length > t2 && (e2 += " ... "), "<Buffer " + e2 + ">";
  }, rr.prototype[Symbol.for("nodejs.util.inspect.custom")] = rr.prototype.inspect, rr.prototype.compare = function(e2, t2, n2, r2, o2) {
    if (e2 instanceof Uint8Array && (e2 = rr.from(e2, e2.offset, e2.byteLength)), !rr.isBuffer(e2)) throw new TypeError('The "target" argument must be one of type Buffer or Uint8Array. Received type ' + typeof e2);
    if (void 0 === t2 && (t2 = 0), void 0 === n2 && (n2 = e2 ? e2.length : 0), void 0 === r2 && (r2 = 0), void 0 === o2 && (o2 = this.length), t2 < 0 || n2 > e2.length || r2 < 0 || o2 > this.length) throw new RangeError("out of range index");
    if (r2 >= o2 && t2 >= n2) return 0;
    if (r2 >= o2) return -1;
    if (t2 >= n2) return 1;
    if (this === e2) return 0;
    let i2 = (o2 >>>= 0) - (r2 >>>= 0), a2 = (n2 >>>= 0) - (t2 >>>= 0);
    const s2 = Math.min(i2, a2), l2 = this.slice(r2, o2), c2 = e2.slice(t2, n2);
    for (let e3 = 0; e3 < s2; ++e3) if (l2[e3] !== c2[e3]) {
      i2 = l2[e3], a2 = c2[e3];
      break;
    }
    return i2 < a2 ? -1 : a2 < i2 ? 1 : 0;
  }, rr.prototype.includes = function(e2, t2, n2) {
    return -1 !== this.indexOf(e2, t2, n2);
  }, rr.prototype.indexOf = function(e2, t2, n2) {
    return pr(this, e2, t2, n2, true);
  }, rr.prototype.lastIndexOf = function(e2, t2, n2) {
    return pr(this, e2, t2, n2, false);
  }, rr.prototype.write = function(e2, t2, n2, r2) {
    if (void 0 === t2) r2 = "utf8", n2 = this.length, t2 = 0;
    else if (void 0 === n2 && "string" == typeof t2) r2 = t2, n2 = this.length, t2 = 0;
    else {
      if (!isFinite(t2)) throw new Error("Buffer.write(string, encoding, offset[, length]) is no longer supported");
      t2 >>>= 0, isFinite(n2) ? (n2 >>>= 0, void 0 === r2 && (r2 = "utf8")) : (r2 = n2, n2 = void 0);
    }
    const o2 = this.length - t2;
    if ((void 0 === n2 || n2 > o2) && (n2 = o2), e2.length > 0 && (n2 < 0 || t2 < 0) || t2 > this.length) throw new RangeError("Attempt to write outside buffer bounds");
    r2 || (r2 = "utf8");
    let i2 = false;
    for (; ; ) switch (r2) {
      case "hex":
        return _r(this, e2, t2, n2);
      case "utf8":
      case "utf-8":
        return mr(this, e2, t2, n2);
      case "ascii":
      case "latin1":
      case "binary":
        return gr(this, e2, t2, n2);
      case "base64":
        return br(this, e2, t2, n2);
      case "ucs2":
      case "ucs-2":
      case "utf16le":
      case "utf-16le":
        return yr(this, e2, t2, n2);
      default:
        if (i2) throw new TypeError("Unknown encoding: " + r2);
        r2 = ("" + r2).toLowerCase(), i2 = true;
    }
  }, rr.prototype.toJSON = function() {
    return { type: "Buffer", data: Array.prototype.slice.call(this._arr || this, 0) };
  };
  const Er = 4096;
  function Sr(e2, t2, n2) {
    let r2 = "";
    n2 = Math.min(e2.length, n2);
    for (let o2 = t2; o2 < n2; ++o2) r2 += String.fromCharCode(127 & e2[o2]);
    return r2;
  }
  function Nr(e2, t2, n2) {
    let r2 = "";
    n2 = Math.min(e2.length, n2);
    for (let o2 = t2; o2 < n2; ++o2) r2 += String.fromCharCode(e2[o2]);
    return r2;
  }
  function Lr(e2, t2, n2) {
    const r2 = e2.length;
    (!t2 || t2 < 0) && (t2 = 0), (!n2 || n2 < 0 || n2 > r2) && (n2 = r2);
    let o2 = "";
    for (let r3 = t2; r3 < n2; ++r3) o2 += Br[e2[r3]];
    return o2;
  }
  function kr(e2, t2, n2) {
    const r2 = e2.slice(t2, n2);
    let o2 = "";
    for (let e3 = 0; e3 < r2.length - 1; e3 += 2) o2 += String.fromCharCode(r2[e3] + 256 * r2[e3 + 1]);
    return o2;
  }
  function Cr(e2, t2, n2) {
    if (e2 % 1 != 0 || e2 < 0) throw new RangeError("offset is not uint");
    if (e2 + t2 > n2) throw new RangeError("Trying to access beyond buffer length");
  }
  function jr(e2, t2, n2, r2, o2, i2) {
    if (!rr.isBuffer(e2)) throw new TypeError('"buffer" argument must be a Buffer instance');
    if (t2 > o2 || t2 < i2) throw new RangeError('"value" argument is out of bounds');
    if (n2 + r2 > e2.length) throw new RangeError("Index out of range");
  }
  function Mr(e2, t2, n2, r2, o2) {
    Or(t2, r2, o2, e2, n2, 7);
    let i2 = Number(t2 & BigInt(4294967295));
    e2[n2++] = i2, i2 >>= 8, e2[n2++] = i2, i2 >>= 8, e2[n2++] = i2, i2 >>= 8, e2[n2++] = i2;
    let a2 = Number(t2 >> BigInt(32) & BigInt(4294967295));
    return e2[n2++] = a2, a2 >>= 8, e2[n2++] = a2, a2 >>= 8, e2[n2++] = a2, a2 >>= 8, e2[n2++] = a2, n2;
  }
  function Ir(e2, t2, n2, r2, o2) {
    Or(t2, r2, o2, e2, n2, 7);
    let i2 = Number(t2 & BigInt(4294967295));
    e2[n2 + 7] = i2, i2 >>= 8, e2[n2 + 6] = i2, i2 >>= 8, e2[n2 + 5] = i2, i2 >>= 8, e2[n2 + 4] = i2;
    let a2 = Number(t2 >> BigInt(32) & BigInt(4294967295));
    return e2[n2 + 3] = a2, a2 >>= 8, e2[n2 + 2] = a2, a2 >>= 8, e2[n2 + 1] = a2, a2 >>= 8, e2[n2] = a2, n2 + 8;
  }
  function Rr(e2, t2, n2, r2, o2, i2) {
    if (n2 + r2 > e2.length) throw new RangeError("Index out of range");
    if (n2 < 0) throw new RangeError("Index out of range");
  }
  function Pr(e2, t2, n2, r2, o2) {
    return t2 = +t2, n2 >>>= 0, o2 || Rr(e2, 0, n2, 4), Yn(e2, t2, n2, r2, 23, 4), n2 + 4;
  }
  function Ar(e2, t2, n2, r2, o2) {
    return t2 = +t2, n2 >>>= 0, o2 || Rr(e2, 0, n2, 8), Yn(e2, t2, n2, r2, 52, 8), n2 + 8;
  }
  rr.prototype.slice = function(e2, t2) {
    const n2 = this.length;
    (e2 = ~~e2) < 0 ? (e2 += n2) < 0 && (e2 = 0) : e2 > n2 && (e2 = n2), (t2 = void 0 === t2 ? n2 : ~~t2) < 0 ? (t2 += n2) < 0 && (t2 = 0) : t2 > n2 && (t2 = n2), t2 < e2 && (t2 = e2);
    const r2 = this.subarray(e2, t2);
    return Object.setPrototypeOf(r2, rr.prototype), r2;
  }, rr.prototype.readUintLE = rr.prototype.readUIntLE = function(e2, t2, n2) {
    e2 >>>= 0, t2 >>>= 0, n2 || Cr(e2, t2, this.length);
    let r2 = this[e2], o2 = 1, i2 = 0;
    for (; ++i2 < t2 && (o2 *= 256); ) r2 += this[e2 + i2] * o2;
    return r2;
  }, rr.prototype.readUintBE = rr.prototype.readUIntBE = function(e2, t2, n2) {
    e2 >>>= 0, t2 >>>= 0, n2 || Cr(e2, t2, this.length);
    let r2 = this[e2 + --t2], o2 = 1;
    for (; t2 > 0 && (o2 *= 256); ) r2 += this[e2 + --t2] * o2;
    return r2;
  }, rr.prototype.readUint8 = rr.prototype.readUInt8 = function(e2, t2) {
    return e2 >>>= 0, t2 || Cr(e2, 1, this.length), this[e2];
  }, rr.prototype.readUint16LE = rr.prototype.readUInt16LE = function(e2, t2) {
    return e2 >>>= 0, t2 || Cr(e2, 2, this.length), this[e2] | this[e2 + 1] << 8;
  }, rr.prototype.readUint16BE = rr.prototype.readUInt16BE = function(e2, t2) {
    return e2 >>>= 0, t2 || Cr(e2, 2, this.length), this[e2] << 8 | this[e2 + 1];
  }, rr.prototype.readUint32LE = rr.prototype.readUInt32LE = function(e2, t2) {
    return e2 >>>= 0, t2 || Cr(e2, 4, this.length), (this[e2] | this[e2 + 1] << 8 | this[e2 + 2] << 16) + 16777216 * this[e2 + 3];
  }, rr.prototype.readUint32BE = rr.prototype.readUInt32BE = function(e2, t2) {
    return e2 >>>= 0, t2 || Cr(e2, 4, this.length), 16777216 * this[e2] + (this[e2 + 1] << 16 | this[e2 + 2] << 8 | this[e2 + 3]);
  }, rr.prototype.readBigUInt64LE = function(e2) {
    Fr(e2 >>>= 0, "offset");
    const t2 = this[e2], n2 = this[e2 + 7];
    void 0 !== t2 && void 0 !== n2 || Dr(e2, this.length - 8);
    const r2 = t2 + 256 * this[++e2] + 65536 * this[++e2] + this[++e2] * 2 ** 24, o2 = this[++e2] + 256 * this[++e2] + 65536 * this[++e2] + n2 * 2 ** 24;
    return BigInt(r2) + (BigInt(o2) << BigInt(32));
  }, rr.prototype.readBigUInt64BE = function(e2) {
    Fr(e2 >>>= 0, "offset");
    const t2 = this[e2], n2 = this[e2 + 7];
    void 0 !== t2 && void 0 !== n2 || Dr(e2, this.length - 8);
    const r2 = t2 * 2 ** 24 + 65536 * this[++e2] + 256 * this[++e2] + this[++e2], o2 = this[++e2] * 2 ** 24 + 65536 * this[++e2] + 256 * this[++e2] + n2;
    return (BigInt(r2) << BigInt(32)) + BigInt(o2);
  }, rr.prototype.readIntLE = function(e2, t2, n2) {
    e2 >>>= 0, t2 >>>= 0, n2 || Cr(e2, t2, this.length);
    let r2 = this[e2], o2 = 1, i2 = 0;
    for (; ++i2 < t2 && (o2 *= 256); ) r2 += this[e2 + i2] * o2;
    return o2 *= 128, r2 >= o2 && (r2 -= Math.pow(2, 8 * t2)), r2;
  }, rr.prototype.readIntBE = function(e2, t2, n2) {
    e2 >>>= 0, t2 >>>= 0, n2 || Cr(e2, t2, this.length);
    let r2 = t2, o2 = 1, i2 = this[e2 + --r2];
    for (; r2 > 0 && (o2 *= 256); ) i2 += this[e2 + --r2] * o2;
    return o2 *= 128, i2 >= o2 && (i2 -= Math.pow(2, 8 * t2)), i2;
  }, rr.prototype.readInt8 = function(e2, t2) {
    return e2 >>>= 0, t2 || Cr(e2, 1, this.length), 128 & this[e2] ? -1 * (255 - this[e2] + 1) : this[e2];
  }, rr.prototype.readInt16LE = function(e2, t2) {
    e2 >>>= 0, t2 || Cr(e2, 2, this.length);
    const n2 = this[e2] | this[e2 + 1] << 8;
    return 32768 & n2 ? 4294901760 | n2 : n2;
  }, rr.prototype.readInt16BE = function(e2, t2) {
    e2 >>>= 0, t2 || Cr(e2, 2, this.length);
    const n2 = this[e2 + 1] | this[e2] << 8;
    return 32768 & n2 ? 4294901760 | n2 : n2;
  }, rr.prototype.readInt32LE = function(e2, t2) {
    return e2 >>>= 0, t2 || Cr(e2, 4, this.length), this[e2] | this[e2 + 1] << 8 | this[e2 + 2] << 16 | this[e2 + 3] << 24;
  }, rr.prototype.readInt32BE = function(e2, t2) {
    return e2 >>>= 0, t2 || Cr(e2, 4, this.length), this[e2] << 24 | this[e2 + 1] << 16 | this[e2 + 2] << 8 | this[e2 + 3];
  }, rr.prototype.readBigInt64LE = function(e2) {
    Fr(e2 >>>= 0, "offset");
    const t2 = this[e2], n2 = this[e2 + 7];
    void 0 !== t2 && void 0 !== n2 || Dr(e2, this.length - 8);
    const r2 = this[e2 + 4] + 256 * this[e2 + 5] + 65536 * this[e2 + 6] + (n2 << 24);
    return (BigInt(r2) << BigInt(32)) + BigInt(t2 + 256 * this[++e2] + 65536 * this[++e2] + this[++e2] * 2 ** 24);
  }, rr.prototype.readBigInt64BE = function(e2) {
    Fr(e2 >>>= 0, "offset");
    const t2 = this[e2], n2 = this[e2 + 7];
    void 0 !== t2 && void 0 !== n2 || Dr(e2, this.length - 8);
    const r2 = (t2 << 24) + 65536 * this[++e2] + 256 * this[++e2] + this[++e2];
    return (BigInt(r2) << BigInt(32)) + BigInt(this[++e2] * 2 ** 24 + 65536 * this[++e2] + 256 * this[++e2] + n2);
  }, rr.prototype.readFloatLE = function(e2, t2) {
    return e2 >>>= 0, t2 || Cr(e2, 4, this.length), Xn(this, e2, true, 23, 4);
  }, rr.prototype.readFloatBE = function(e2, t2) {
    return e2 >>>= 0, t2 || Cr(e2, 4, this.length), Xn(this, e2, false, 23, 4);
  }, rr.prototype.readDoubleLE = function(e2, t2) {
    return e2 >>>= 0, t2 || Cr(e2, 8, this.length), Xn(this, e2, true, 52, 8);
  }, rr.prototype.readDoubleBE = function(e2, t2) {
    return e2 >>>= 0, t2 || Cr(e2, 8, this.length), Xn(this, e2, false, 52, 8);
  }, rr.prototype.writeUintLE = rr.prototype.writeUIntLE = function(e2, t2, n2, r2) {
    if (e2 = +e2, t2 >>>= 0, n2 >>>= 0, !r2) {
      jr(this, e2, t2, n2, Math.pow(2, 8 * n2) - 1, 0);
    }
    let o2 = 1, i2 = 0;
    for (this[t2] = 255 & e2; ++i2 < n2 && (o2 *= 256); ) this[t2 + i2] = e2 / o2 & 255;
    return t2 + n2;
  }, rr.prototype.writeUintBE = rr.prototype.writeUIntBE = function(e2, t2, n2, r2) {
    if (e2 = +e2, t2 >>>= 0, n2 >>>= 0, !r2) {
      jr(this, e2, t2, n2, Math.pow(2, 8 * n2) - 1, 0);
    }
    let o2 = n2 - 1, i2 = 1;
    for (this[t2 + o2] = 255 & e2; --o2 >= 0 && (i2 *= 256); ) this[t2 + o2] = e2 / i2 & 255;
    return t2 + n2;
  }, rr.prototype.writeUint8 = rr.prototype.writeUInt8 = function(e2, t2, n2) {
    return e2 = +e2, t2 >>>= 0, n2 || jr(this, e2, t2, 1, 255, 0), this[t2] = 255 & e2, t2 + 1;
  }, rr.prototype.writeUint16LE = rr.prototype.writeUInt16LE = function(e2, t2, n2) {
    return e2 = +e2, t2 >>>= 0, n2 || jr(this, e2, t2, 2, 65535, 0), this[t2] = 255 & e2, this[t2 + 1] = e2 >>> 8, t2 + 2;
  }, rr.prototype.writeUint16BE = rr.prototype.writeUInt16BE = function(e2, t2, n2) {
    return e2 = +e2, t2 >>>= 0, n2 || jr(this, e2, t2, 2, 65535, 0), this[t2] = e2 >>> 8, this[t2 + 1] = 255 & e2, t2 + 2;
  }, rr.prototype.writeUint32LE = rr.prototype.writeUInt32LE = function(e2, t2, n2) {
    return e2 = +e2, t2 >>>= 0, n2 || jr(this, e2, t2, 4, 4294967295, 0), this[t2 + 3] = e2 >>> 24, this[t2 + 2] = e2 >>> 16, this[t2 + 1] = e2 >>> 8, this[t2] = 255 & e2, t2 + 4;
  }, rr.prototype.writeUint32BE = rr.prototype.writeUInt32BE = function(e2, t2, n2) {
    return e2 = +e2, t2 >>>= 0, n2 || jr(this, e2, t2, 4, 4294967295, 0), this[t2] = e2 >>> 24, this[t2 + 1] = e2 >>> 16, this[t2 + 2] = e2 >>> 8, this[t2 + 3] = 255 & e2, t2 + 4;
  }, rr.prototype.writeBigUInt64LE = function(e2, t2 = 0) {
    return Mr(this, e2, t2, BigInt(0), BigInt("0xffffffffffffffff"));
  }, rr.prototype.writeBigUInt64BE = function(e2, t2 = 0) {
    return Ir(this, e2, t2, BigInt(0), BigInt("0xffffffffffffffff"));
  }, rr.prototype.writeIntLE = function(e2, t2, n2, r2) {
    if (e2 = +e2, t2 >>>= 0, !r2) {
      const r3 = Math.pow(2, 8 * n2 - 1);
      jr(this, e2, t2, n2, r3 - 1, -r3);
    }
    let o2 = 0, i2 = 1, a2 = 0;
    for (this[t2] = 255 & e2; ++o2 < n2 && (i2 *= 256); ) e2 < 0 && 0 === a2 && 0 !== this[t2 + o2 - 1] && (a2 = 1), this[t2 + o2] = (e2 / i2 | 0) - a2 & 255;
    return t2 + n2;
  }, rr.prototype.writeIntBE = function(e2, t2, n2, r2) {
    if (e2 = +e2, t2 >>>= 0, !r2) {
      const r3 = Math.pow(2, 8 * n2 - 1);
      jr(this, e2, t2, n2, r3 - 1, -r3);
    }
    let o2 = n2 - 1, i2 = 1, a2 = 0;
    for (this[t2 + o2] = 255 & e2; --o2 >= 0 && (i2 *= 256); ) e2 < 0 && 0 === a2 && 0 !== this[t2 + o2 + 1] && (a2 = 1), this[t2 + o2] = (e2 / i2 | 0) - a2 & 255;
    return t2 + n2;
  }, rr.prototype.writeInt8 = function(e2, t2, n2) {
    return e2 = +e2, t2 >>>= 0, n2 || jr(this, e2, t2, 1, 127, -128), e2 < 0 && (e2 = 255 + e2 + 1), this[t2] = 255 & e2, t2 + 1;
  }, rr.prototype.writeInt16LE = function(e2, t2, n2) {
    return e2 = +e2, t2 >>>= 0, n2 || jr(this, e2, t2, 2, 32767, -32768), this[t2] = 255 & e2, this[t2 + 1] = e2 >>> 8, t2 + 2;
  }, rr.prototype.writeInt16BE = function(e2, t2, n2) {
    return e2 = +e2, t2 >>>= 0, n2 || jr(this, e2, t2, 2, 32767, -32768), this[t2] = e2 >>> 8, this[t2 + 1] = 255 & e2, t2 + 2;
  }, rr.prototype.writeInt32LE = function(e2, t2, n2) {
    return e2 = +e2, t2 >>>= 0, n2 || jr(this, e2, t2, 4, 2147483647, -2147483648), this[t2] = 255 & e2, this[t2 + 1] = e2 >>> 8, this[t2 + 2] = e2 >>> 16, this[t2 + 3] = e2 >>> 24, t2 + 4;
  }, rr.prototype.writeInt32BE = function(e2, t2, n2) {
    return e2 = +e2, t2 >>>= 0, n2 || jr(this, e2, t2, 4, 2147483647, -2147483648), e2 < 0 && (e2 = 4294967295 + e2 + 1), this[t2] = e2 >>> 24, this[t2 + 1] = e2 >>> 16, this[t2 + 2] = e2 >>> 8, this[t2 + 3] = 255 & e2, t2 + 4;
  }, rr.prototype.writeBigInt64LE = function(e2, t2 = 0) {
    return Mr(this, e2, t2, -BigInt("0x8000000000000000"), BigInt("0x7fffffffffffffff"));
  }, rr.prototype.writeBigInt64BE = function(e2, t2 = 0) {
    return Ir(this, e2, t2, -BigInt("0x8000000000000000"), BigInt("0x7fffffffffffffff"));
  }, rr.prototype.writeFloatLE = function(e2, t2, n2) {
    return Pr(this, e2, t2, true, n2);
  }, rr.prototype.writeFloatBE = function(e2, t2, n2) {
    return Pr(this, e2, t2, false, n2);
  }, rr.prototype.writeDoubleLE = function(e2, t2, n2) {
    return Ar(this, e2, t2, true, n2);
  }, rr.prototype.writeDoubleBE = function(e2, t2, n2) {
    return Ar(this, e2, t2, false, n2);
  }, rr.prototype.copy = function(e2, t2, n2, r2) {
    if (!rr.isBuffer(e2)) throw new TypeError("argument should be a Buffer");
    if (n2 || (n2 = 0), r2 || 0 === r2 || (r2 = this.length), t2 >= e2.length && (t2 = e2.length), t2 || (t2 = 0), r2 > 0 && r2 < n2 && (r2 = n2), r2 === n2) return 0;
    if (0 === e2.length || 0 === this.length) return 0;
    if (t2 < 0) throw new RangeError("targetStart out of bounds");
    if (n2 < 0 || n2 >= this.length) throw new RangeError("Index out of range");
    if (r2 < 0) throw new RangeError("sourceEnd out of bounds");
    r2 > this.length && (r2 = this.length), e2.length - t2 < r2 - n2 && (r2 = e2.length - t2 + n2);
    const o2 = r2 - n2;
    return this === e2 ? this.copyWithin(t2, n2, r2) : Uint8Array.prototype.set.call(e2, this.subarray(n2, r2), t2), o2;
  }, rr.prototype.fill = function(e2, t2, n2, r2) {
    if ("string" == typeof e2) {
      if ("string" == typeof t2 ? (r2 = t2, t2 = 0, n2 = this.length) : "string" == typeof n2 && (r2 = n2, n2 = this.length), void 0 !== r2 && "string" != typeof r2) throw new TypeError("encoding must be a string");
      if ("string" == typeof r2 && !rr.isEncoding(r2)) throw new TypeError("Unknown encoding: " + r2);
      if (1 === e2.length) {
        const t3 = e2.charCodeAt(0);
        ("utf8" === r2 && t3 < 128 || "latin1" === r2) && (e2 = t3);
      }
    } else "number" == typeof e2 ? e2 &= 255 : "boolean" == typeof e2 && (e2 = Number(e2));
    if (t2 < 0 || this.length < t2 || this.length < n2) throw new RangeError("Out of range index");
    if (n2 <= t2) return this;
    let o2;
    if (t2 >>>= 0, n2 = void 0 === n2 ? this.length : n2 >>> 0, e2 || (e2 = 0), "number" == typeof e2) for (o2 = t2; o2 < n2; ++o2) this[o2] = e2;
    else {
      const i2 = rr.isBuffer(e2) ? e2 : rr.from(e2, r2), a2 = i2.length;
      if (0 === a2) throw new TypeError('The value "' + e2 + '" is invalid for argument "value"');
      for (o2 = 0; o2 < n2 - t2; ++o2) this[o2 + t2] = i2[o2 % a2];
    }
    return this;
  };
  const xr = {};
  function Tr(e2, t2, n2) {
    xr[e2] = class extends n2 {
      constructor() {
        super(), Object.defineProperty(this, "message", { value: t2.apply(this, arguments), writable: true, configurable: true }), this.name = `${this.name} [${e2}]`, this.stack, delete this.name;
      }
      get code() {
        return e2;
      }
      set code(e3) {
        Object.defineProperty(this, "code", { configurable: true, enumerable: true, value: e3, writable: true });
      }
      toString() {
        return `${this.name} [${e2}]: ${this.message}`;
      }
    };
  }
  function Ur(e2) {
    let t2 = "", n2 = e2.length;
    const r2 = "-" === e2[0] ? 1 : 0;
    for (; n2 >= r2 + 4; n2 -= 3) t2 = `_${e2.slice(n2 - 3, n2)}${t2}`;
    return `${e2.slice(0, n2)}${t2}`;
  }
  function Or(e2, t2, n2, r2, o2, i2) {
    if (e2 > n2 || e2 < t2) {
      const n3 = "bigint" == typeof t2 ? "n" : "";
      let r3;
      throw r3 = 0 === t2 || t2 === BigInt(0) ? `>= 0${n3} and < 2${n3} ** ${8 * (i2 + 1)}${n3}` : `>= -(2${n3} ** ${8 * (i2 + 1) - 1}${n3}) and < 2 ** ${8 * (i2 + 1) - 1}${n3}`, new xr.ERR_OUT_OF_RANGE("value", r3, e2);
    }
    !function(e3, t3, n3) {
      Fr(t3, "offset"), void 0 !== e3[t3] && void 0 !== e3[t3 + n3] || Dr(t3, e3.length - (n3 + 1));
    }(r2, o2, i2);
  }
  function Fr(e2, t2) {
    if ("number" != typeof e2) throw new xr.ERR_INVALID_ARG_TYPE(t2, "number", e2);
  }
  function Dr(e2, t2, n2) {
    if (Math.floor(e2) !== e2) throw Fr(e2, n2), new xr.ERR_OUT_OF_RANGE("offset", "an integer", e2);
    if (t2 < 0) throw new xr.ERR_BUFFER_OUT_OF_BOUNDS();
    throw new xr.ERR_OUT_OF_RANGE("offset", `>= 0 and <= ${t2}`, e2);
  }
  Tr("ERR_BUFFER_OUT_OF_BOUNDS", function(e2) {
    return e2 ? `${e2} is outside of buffer bounds` : "Attempt to access memory outside buffer bounds";
  }, RangeError), Tr("ERR_INVALID_ARG_TYPE", function(e2, t2) {
    return `The "${e2}" argument must be of type number. Received type ${typeof t2}`;
  }, TypeError), Tr("ERR_OUT_OF_RANGE", function(e2, t2, n2) {
    let r2 = `The value of "${e2}" is out of range.`, o2 = n2;
    return Number.isInteger(n2) && Math.abs(n2) > 2 ** 32 ? o2 = Ur(String(n2)) : "bigint" == typeof n2 && (o2 = String(n2), (n2 > BigInt(2) ** BigInt(32) || n2 < -(BigInt(2) ** BigInt(32))) && (o2 = Ur(o2)), o2 += "n"), r2 += ` It must be ${t2}. Received ${o2}`, r2;
  }, RangeError);
  const zr = /[^+/0-9A-Za-z-_]/g;
  function Vr(e2, t2) {
    let n2;
    t2 = t2 || 1 / 0;
    const r2 = e2.length;
    let o2 = null;
    const i2 = [];
    for (let a2 = 0; a2 < r2; ++a2) {
      if (n2 = e2.charCodeAt(a2), n2 > 55295 && n2 < 57344) {
        if (!o2) {
          if (n2 > 56319) {
            (t2 -= 3) > -1 && i2.push(239, 191, 189);
            continue;
          }
          if (a2 + 1 === r2) {
            (t2 -= 3) > -1 && i2.push(239, 191, 189);
            continue;
          }
          o2 = n2;
          continue;
        }
        if (n2 < 56320) {
          (t2 -= 3) > -1 && i2.push(239, 191, 189), o2 = n2;
          continue;
        }
        n2 = 65536 + (o2 - 55296 << 10 | n2 - 56320);
      } else o2 && (t2 -= 3) > -1 && i2.push(239, 191, 189);
      if (o2 = null, n2 < 128) {
        if ((t2 -= 1) < 0) break;
        i2.push(n2);
      } else if (n2 < 2048) {
        if ((t2 -= 2) < 0) break;
        i2.push(n2 >> 6 | 192, 63 & n2 | 128);
      } else if (n2 < 65536) {
        if ((t2 -= 3) < 0) break;
        i2.push(n2 >> 12 | 224, n2 >> 6 & 63 | 128, 63 & n2 | 128);
      } else {
        if (!(n2 < 1114112)) throw new Error("Invalid code point");
        if ((t2 -= 4) < 0) break;
        i2.push(n2 >> 18 | 240, n2 >> 12 & 63 | 128, n2 >> 6 & 63 | 128, 63 & n2 | 128);
      }
    }
    return i2;
  }
  function $r(e2) {
    return qn(function(e3) {
      if ((e3 = (e3 = e3.split("=")[0]).trim().replace(zr, "")).length < 2) return "";
      for (; e3.length % 4 != 0; ) e3 += "=";
      return e3;
    }(e2));
  }
  function Jr(e2, t2, n2, r2) {
    let o2;
    for (o2 = 0; o2 < r2 && !(o2 + n2 >= t2.length || o2 >= e2.length); ++o2) t2[o2 + n2] = e2[o2];
    return o2;
  }
  const Br = function() {
    const e2 = "0123456789abcdef", t2 = new Array(256);
    for (let n2 = 0; n2 < 16; ++n2) {
      const r2 = 16 * n2;
      for (let o2 = 0; o2 < 16; ++o2) t2[r2 + o2] = e2[n2] + e2[o2];
    }
    return t2;
  }(), Gr = 256, Zr = 2, Hr = rr.from([3, 0, 7, 14, 0]), qr = "Ldalvik/annotation/Throws;", Wr = rr.from([0]);
  class Kr {
    constructor() {
      this.classes = [];
    }
    addClass(e2) {
      this.classes.push(e2);
    }
    build() {
      const e2 = function(e3) {
        const t3 = /* @__PURE__ */ new Set(), n3 = /* @__PURE__ */ new Set(), r3 = {}, o3 = [], i3 = [], a3 = {}, s3 = /* @__PURE__ */ new Set(), l3 = /* @__PURE__ */ new Set();
        function c3(e4, o4) {
          const i4 = [e4].concat(o4), a4 = i4.join("|");
          if (void 0 !== r3[a4]) return a4;
          t3.add(e4), n3.add(e4), o4.forEach((e5) => {
            t3.add(e5), n3.add(e5);
          });
          const s4 = i4.map(to).join("");
          return t3.add(s4), r3[a4] = [a4, s4, e4, o4], a4;
        }
        e3.forEach((e4) => {
          const { name: r4, superClass: d4, sourceFileName: u4 } = e4;
          t3.add("this"), t3.add(r4), n3.add(r4), t3.add(d4), n3.add(d4), t3.add(u4), e4.interfaces.forEach((e5) => {
            t3.add(e5), n3.add(e5);
          }), e4.fields.forEach((r5) => {
            const [i4, a4] = r5;
            t3.add(i4), t3.add(a4), n3.add(a4), o3.push([e4.name, a4, i4]);
          }), e4.methods.some(([e5]) => "<init>" === e5) || (e4.methods.unshift(["<init>", "V", []]), s3.add(r4)), e4.methods.forEach((o4) => {
            const [u5, h4, p4, f4 = [], _4] = o4;
            t3.add(u5);
            const m4 = c3(h4, p4);
            let g4 = null;
            if (f4.length > 0) {
              const e5 = f4.slice();
              e5.sort(), g4 = e5.join("|");
              let r5 = a3[g4];
              void 0 === r5 && (r5 = { id: g4, types: e5 }, a3[g4] = r5), t3.add(qr), n3.add(qr), f4.forEach((e6) => {
                t3.add(e6), n3.add(e6);
              }), t3.add("value");
            }
            if (i3.push([e4.name, m4, u5, g4, _4]), "<init>" === u5) {
              l3.add(r4 + "|" + m4);
              const e5 = d4 + "|" + m4;
              s3.has(r4) && !l3.has(e5) && (i3.push([d4, m4, u5, null, 0]), l3.add(e5));
            }
          });
        });
        const d3 = Array.from(t3);
        d3.sort();
        const u3 = d3.reduce((e4, t4, n4) => (e4[t4] = n4, e4), {}), h3 = Array.from(n3).map((e4) => u3[e4]);
        h3.sort(Qr);
        const p3 = h3.reduce((e4, t4, n4) => (e4[d3[t4]] = n4, e4), {}), f3 = Object.keys(r3).map((e4) => r3[e4]);
        f3.sort(Xr);
        const _3 = {}, m3 = f3.map((e4) => {
          const [, t4, n4, r4] = e4;
          let o4;
          if (r4.length > 0) {
            const e5 = r4.join("|");
            o4 = _3[e5], void 0 === o4 && (o4 = { types: r4.map((e6) => p3[e6]), offset: -1 }, _3[e5] = o4);
          } else o4 = null;
          return [u3[t4], p3[n4], o4];
        }), g3 = f3.reduce((e4, t4, n4) => {
          const [r4] = t4;
          return e4[r4] = n4, e4;
        }, {}), b3 = Object.keys(_3).map((e4) => _3[e4]), y3 = o3.map((e4) => {
          const [t4, n4, r4] = e4;
          return [p3[t4], p3[n4], u3[r4]];
        });
        y3.sort(Yr);
        const v3 = i3.map((e4) => {
          const [t4, n4, r4, o4, i4] = e4;
          return [p3[t4], g3[n4], u3[r4], o4, i4];
        });
        v3.sort(eo);
        const w3 = Object.keys(a3).map((e4) => a3[e4]).map((e4) => ({ id: e4.id, type: p3[qr], value: u3.value, thrownTypes: e4.types.map((e5) => p3[e5]), offset: -1 })), E3 = w3.map((e4) => ({ id: e4.id, items: [e4], offset: -1 })), S3 = E3.reduce((e4, t4, n4) => (e4[t4.id] = n4, e4), {}), N3 = {}, L3 = [], k3 = e3.map((e4) => {
          const t4 = p3[e4.name], n4 = 1, r4 = p3[e4.superClass];
          let o4;
          const i4 = e4.interfaces.map((e5) => p3[e5]);
          if (i4.length > 0) {
            i4.sort(Qr);
            const e5 = i4.join("|");
            o4 = N3[e5], void 0 === o4 && (o4 = { types: i4, offset: -1 }, N3[e5] = o4);
          } else o4 = null;
          const a4 = u3[e4.sourceFileName], l4 = v3.reduce((e5, n5, r5) => {
            const [o5, i5, a5, s4, l5] = n5;
            return o5 === t4 && e5.push([r5, a5, s4, i5, l5]), e5;
          }, []);
          let c4 = null;
          const d4 = l4.filter(([, , e5]) => null !== e5).map(([e5, , t5]) => [e5, E3[S3[t5]]]);
          d4.length > 0 && (c4 = { methods: d4, offset: -1 }, L3.push(c4));
          const h4 = y3.reduce((e5, n5, r5) => {
            const [o5] = n5;
            return o5 === t4 && e5.push([r5 > 0 ? 1 : 0, 1]), e5;
          }, []), f4 = u3["<init>"], _4 = l4.filter(([, e5]) => e5 === f4).map(([t5, , , n5]) => {
            if (s3.has(e4.name)) {
              let e5 = -1;
              const o5 = v3.length;
              for (let t6 = 0; t6 !== o5; t6++) {
                const [o6, i5, a5] = v3[t6];
                if (o6 === r4 && a5 === f4 && i5 === n5) {
                  e5 = t6;
                  break;
                }
              }
              return [t5, 65537, e5];
            }
            return [t5, 65793, -1];
          }), m4 = function(e5) {
            let t5 = 0;
            return e5.map(([e6, n5], r5) => {
              let o5;
              return o5 = 0 === r5 ? [e6, n5] : [e6 - t5, n5], t5 = e6, o5;
            });
          }(l4.filter(([, e5]) => e5 !== f4).map(([e5, , , , t5]) => [e5, 1 | t5 | Gr]));
          return { index: t4, accessFlags: n4, superClassIndex: r4, interfaces: o4, sourceFileIndex: a4, annotationsDirectory: c4, classData: { instanceFields: h4, constructorMethods: _4, virtualMethods: m4, offset: -1 } };
        }), C3 = Object.keys(N3).map((e4) => N3[e4]);
        return { classes: k3, interfaces: C3, fields: y3, methods: v3, protos: m3, parameters: b3, annotationDirectories: L3, annotationSets: E3, throwsAnnotations: w3, types: h3, strings: d3 };
      }(this.classes), { classes: t2, interfaces: n2, fields: r2, methods: o2, protos: i2, parameters: a2, annotationDirectories: s2, annotationSets: l2, throwsAnnotations: c2, types: d2, strings: u2 } = e2;
      let h2 = 0;
      h2 += 112;
      const p2 = h2, f2 = 4 * u2.length;
      h2 += f2;
      const _2 = h2, m2 = 4 * d2.length;
      h2 += m2;
      const g2 = h2, b2 = 12 * i2.length;
      h2 += b2;
      const y2 = h2, v2 = 8 * r2.length;
      h2 += v2;
      const w2 = h2, E2 = 8 * o2.length;
      h2 += E2;
      const S2 = h2, N2 = 32 * t2.length;
      h2 += N2;
      const L2 = h2, k2 = l2.map((e3) => {
        const t3 = h2;
        return e3.offset = t3, h2 += 4 + 4 * e3.items.length, t3;
      }), C2 = t2.reduce((e3, t3) => (t3.classData.constructorMethods.forEach((t4) => {
        const [, n3, r3] = t4;
        0 === (n3 & Gr) && r3 >= 0 && (t4.push(h2), e3.push({ offset: h2, superConstructor: r3 }), h2 += 24);
      }), e3), []);
      s2.forEach((e3) => {
        e3.offset = h2, h2 += 16 + 8 * e3.methods.length;
      });
      const j2 = n2.map((e3) => {
        h2 = ro(h2, 4);
        const t3 = h2;
        return e3.offset = t3, h2 += 4 + 2 * e3.types.length, t3;
      }), M2 = a2.map((e3) => {
        h2 = ro(h2, 4);
        const t3 = h2;
        return e3.offset = t3, h2 += 4 + 2 * e3.types.length, t3;
      }), I2 = [], R2 = u2.map((e3) => {
        const t3 = h2, n3 = rr.from(no(e3.length)), r3 = rr.from(e3, "utf8"), o3 = rr.concat([n3, r3, Wr]);
        return I2.push(o3), h2 += o3.length, t3;
      }), P2 = C2.map((e3) => {
        const t3 = h2;
        return h2 += Hr.length, t3;
      }), A2 = c2.map((e3) => {
        const t3 = function(e4) {
          const { thrownTypes: t4 } = e4;
          return rr.from([Zr].concat(no(e4.type)).concat([1]).concat(no(e4.value)).concat([28, t4.length]).concat(t4.reduce((e5, t5) => (e5.push(24, t5), e5), [])));
        }(e3);
        return e3.offset = h2, h2 += t3.length, t3;
      }), x2 = t2.map((e3, t3) => {
        e3.classData.offset = h2;
        const n3 = function(e4) {
          const { instanceFields: t4, constructorMethods: n4, virtualMethods: r3 } = e4.classData, o3 = 0;
          return rr.from([o3].concat(no(t4.length)).concat(no(n4.length)).concat(no(r3.length)).concat(t4.reduce((e5, [t5, n5]) => e5.concat(no(t5)).concat(no(n5)), [])).concat(n4.reduce((e5, [t5, n5, , r4]) => e5.concat(no(t5)).concat(no(n5)).concat(no(r4 || 0)), [])).concat(r3.reduce((e5, [t5, n5]) => {
            const r4 = 0;
            return e5.concat(no(t5)).concat(no(n5)).concat([r4]);
          }, [])));
        }(e3);
        return h2 += n3.length, n3;
      });
      h2 = ro(h2, 4);
      const T2 = h2, U2 = n2.length + a2.length, O2 = 4 + (r2.length > 0 ? 1 : 0) + 2 + l2.length + C2.length + s2.length + (U2 > 0 ? 1 : 0) + 1 + P2.length + c2.length + t2.length + 1;
      h2 += 4 + 12 * O2;
      const F2 = h2 - L2, D2 = h2, z2 = rr.alloc(D2);
      z2.write("dex\n035"), z2.writeUInt32LE(D2, 32), z2.writeUInt32LE(112, 36), z2.writeUInt32LE(305419896, 40), z2.writeUInt32LE(0, 44), z2.writeUInt32LE(0, 48), z2.writeUInt32LE(T2, 52), z2.writeUInt32LE(u2.length, 56), z2.writeUInt32LE(p2, 60), z2.writeUInt32LE(d2.length, 64), z2.writeUInt32LE(_2, 68), z2.writeUInt32LE(i2.length, 72), z2.writeUInt32LE(g2, 76), z2.writeUInt32LE(r2.length, 80), z2.writeUInt32LE(r2.length > 0 ? y2 : 0, 84), z2.writeUInt32LE(o2.length, 88), z2.writeUInt32LE(w2, 92), z2.writeUInt32LE(t2.length, 96), z2.writeUInt32LE(S2, 100), z2.writeUInt32LE(F2, 104), z2.writeUInt32LE(L2, 108), R2.forEach((e3, t3) => {
        z2.writeUInt32LE(e3, p2 + 4 * t3);
      }), d2.forEach((e3, t3) => {
        z2.writeUInt32LE(e3, _2 + 4 * t3);
      }), i2.forEach((e3, t3) => {
        const [n3, r3, o3] = e3, i3 = g2 + 12 * t3;
        z2.writeUInt32LE(n3, i3), z2.writeUInt32LE(r3, i3 + 4), z2.writeUInt32LE(null !== o3 ? o3.offset : 0, i3 + 8);
      }), r2.forEach((e3, t3) => {
        const [n3, r3, o3] = e3, i3 = y2 + 8 * t3;
        z2.writeUInt16LE(n3, i3), z2.writeUInt16LE(r3, i3 + 2), z2.writeUInt32LE(o3, i3 + 4);
      }), o2.forEach((e3, t3) => {
        const [n3, r3, o3] = e3, i3 = w2 + 8 * t3;
        z2.writeUInt16LE(n3, i3), z2.writeUInt16LE(r3, i3 + 2), z2.writeUInt32LE(o3, i3 + 4);
      }), t2.forEach((e3, t3) => {
        const { interfaces: n3, annotationsDirectory: r3 } = e3, o3 = null !== n3 ? n3.offset : 0, i3 = null !== r3 ? r3.offset : 0, a3 = S2 + 32 * t3;
        z2.writeUInt32LE(e3.index, a3), z2.writeUInt32LE(e3.accessFlags, a3 + 4), z2.writeUInt32LE(e3.superClassIndex, a3 + 8), z2.writeUInt32LE(o3, a3 + 12), z2.writeUInt32LE(e3.sourceFileIndex, a3 + 16), z2.writeUInt32LE(i3, a3 + 20), z2.writeUInt32LE(e3.classData.offset, a3 + 24), z2.writeUInt32LE(0, a3 + 28);
      }), l2.forEach((e3, t3) => {
        const { items: n3 } = e3, r3 = k2[t3];
        z2.writeUInt32LE(n3.length, r3), n3.forEach((e4, t4) => {
          z2.writeUInt32LE(e4.offset, r3 + 4 + 4 * t4);
        });
      }), C2.forEach((e3, t3) => {
        const { offset: n3, superConstructor: r3 } = e3;
        z2.writeUInt16LE(1, n3), z2.writeUInt16LE(1, n3 + 2), z2.writeUInt16LE(1, n3 + 4), z2.writeUInt16LE(0, n3 + 6), z2.writeUInt32LE(P2[t3], n3 + 8), z2.writeUInt32LE(4, n3 + 12), z2.writeUInt16LE(4208, n3 + 16), z2.writeUInt16LE(r3, n3 + 18), z2.writeUInt16LE(0, n3 + 20), z2.writeUInt16LE(14, n3 + 22);
      }), s2.forEach((e3) => {
        const t3 = e3.offset, n3 = e3.methods.length;
        z2.writeUInt32LE(0, t3), z2.writeUInt32LE(0, t3 + 4), z2.writeUInt32LE(n3, t3 + 8), z2.writeUInt32LE(0, t3 + 12), e3.methods.forEach((e4, n4) => {
          const r3 = t3 + 16 + 8 * n4, [o3, i3] = e4;
          z2.writeUInt32LE(o3, r3), z2.writeUInt32LE(i3.offset, r3 + 4);
        });
      }), n2.forEach((e3, t3) => {
        const n3 = j2[t3];
        z2.writeUInt32LE(e3.types.length, n3), e3.types.forEach((e4, t4) => {
          z2.writeUInt16LE(e4, n3 + 4 + 2 * t4);
        });
      }), a2.forEach((e3, t3) => {
        const n3 = M2[t3];
        z2.writeUInt32LE(e3.types.length, n3), e3.types.forEach((e4, t4) => {
          z2.writeUInt16LE(e4, n3 + 4 + 2 * t4);
        });
      }), I2.forEach((e3, t3) => {
        e3.copy(z2, R2[t3]);
      }), P2.forEach((e3) => {
        Hr.copy(z2, e3);
      }), A2.forEach((e3, t3) => {
        e3.copy(z2, c2[t3].offset);
      }), x2.forEach((e3, n3) => {
        e3.copy(z2, t2[n3].classData.offset);
      }), z2.writeUInt32LE(O2, T2);
      const V2 = [[0, 1, 0], [1, u2.length, p2], [2, d2.length, _2], [3, i2.length, g2]];
      r2.length > 0 && V2.push([4, r2.length, y2]), V2.push([5, o2.length, w2]), V2.push([6, t2.length, S2]), l2.forEach((e3, t3) => {
        V2.push([4099, e3.items.length, k2[t3]]);
      }), C2.forEach((e3) => {
        V2.push([8193, 1, e3.offset]);
      }), s2.forEach((e3) => {
        V2.push([8198, 1, e3.offset]);
      }), U2 > 0 && V2.push([4097, U2, j2.concat(M2)[0]]), V2.push([8194, u2.length, R2[0]]), P2.forEach((e3) => {
        V2.push([8195, 1, e3]);
      }), c2.forEach((e3) => {
        V2.push([8196, 1, e3.offset]);
      }), t2.forEach((e3) => {
        V2.push([8192, 1, e3.classData.offset]);
      }), V2.push([4096, 1, T2]), V2.forEach((e3, t3) => {
        const [n3, r3, o3] = e3, i3 = T2 + 4 + 12 * t3;
        z2.writeUInt16LE(n3, i3), z2.writeUInt32LE(r3, i3 + 4), z2.writeUInt32LE(o3, i3 + 8);
      });
      const $2 = new Checksum("sha1");
      return $2.update(z2.slice(32)), rr.from($2.getDigest()).copy(z2, 12), z2.writeUInt32LE(function(e3, t3) {
        let n3 = 1, r3 = 0;
        const o3 = e3.length;
        for (let i3 = t3; i3 < o3; i3++) n3 = (n3 + e3[i3]) % 65521, r3 = (r3 + n3) % 65521;
        return (r3 << 16 | n3) >>> 0;
      }(z2, 12), 8), z2;
    }
  }
  function Qr(e2, t2) {
    return e2 - t2;
  }
  function Xr(e2, t2) {
    const [, , n2, r2] = e2, [, , o2, i2] = t2;
    if (n2 < o2) return -1;
    if (n2 > o2) return 1;
    const a2 = r2.join("|"), s2 = i2.join("|");
    return a2 < s2 ? -1 : a2 > s2 ? 1 : 0;
  }
  function Yr(e2, t2) {
    const [n2, r2, o2] = e2, [i2, a2, s2] = t2;
    return n2 !== i2 ? n2 - i2 : o2 !== s2 ? o2 - s2 : r2 - a2;
  }
  function eo(e2, t2) {
    const [n2, r2, o2] = e2, [i2, a2, s2] = t2;
    return n2 !== i2 ? n2 - i2 : o2 !== s2 ? o2 - s2 : r2 - a2;
  }
  function to(e2) {
    const t2 = e2[0];
    return "L" === t2 || "[" === t2 ? "L" : e2;
  }
  function no(e2) {
    if (e2 <= 127) return [e2];
    const t2 = [];
    let n2 = false;
    do {
      let r2 = 127 & e2;
      n2 = 0 !== (e2 >>= 7), n2 && (r2 |= 128), t2.push(r2);
    } while (n2);
    return t2;
  }
  function ro(e2, t2) {
    const n2 = e2 % t2;
    return 0 === n2 ? e2 : e2 + t2 - n2;
  }
  let oo = null, io = null;
  function ao(e2, t2, n2) {
    let r2 = co(e2);
    return null === r2 && (0 === e2.indexOf("[") ? r2 = ho(e2, t2, n2) : ("L" === e2[0] && ";" === e2[e2.length - 1] && (e2 = e2.substring(1, e2.length - 1)), r2 = function(e3, t3, n3) {
      const r3 = n3._types[t3 ? 1 : 0];
      let o2 = r3[e3];
      if (void 0 !== o2) return o2;
      o2 = "java.lang.Object" === e3 ? function(e4) {
        return { name: "Ljava/lang/Object;", type: "pointer", size: 1, defaultValue: NULL, isCompatible(e5) {
          if (null === e5) return true;
          if (void 0 === e5) return false;
          return !!(e5.$h instanceof NativePointer) || "string" == typeof e5;
        }, fromJni: (t4, n4, r4) => t4.isNull() ? null : e4.cast(t4, e4.use("java.lang.Object"), r4), toJni: (e5, t4) => null === e5 ? NULL : "string" == typeof e5 ? t4.newStringUtf(e5) : e5.$h };
      }(n3) : function(e4, t4, n4) {
        let r4 = null, o3 = null, i2 = null;
        function a2() {
          return null === r4 && (r4 = n4.use(e4).class), r4;
        }
        function s2(e5) {
          const t5 = a2();
          return null === o3 && (o3 = t5.isInstance.overload("java.lang.Object")), o3.call(t5, e5);
        }
        function l2() {
          if (null === i2) {
            const e5 = a2();
            i2 = n4.use("java.lang.String").class.isAssignableFrom(e5);
          }
          return i2;
        }
        return { name: _o(e4), type: "pointer", size: 1, defaultValue: NULL, isCompatible(e5) {
          if (null === e5) return true;
          if (void 0 === e5) return false;
          return e5.$h instanceof NativePointer ? s2(e5) : "string" == typeof e5 && l2();
        }, fromJni: (r5, o4, i3) => r5.isNull() ? null : l2() && t4 ? o4.stringFromJni(r5) : n4.cast(r5, n4.use(e4), i3), toJni: (e5, t5) => null === e5 ? NULL : "string" == typeof e5 ? t5.newStringUtf(e5) : e5.$h, toString() {
          return this.name;
        } };
      }(e3, t3, n3);
      return r3[e3] = o2, o2;
    }(e2, t2, n2))), Object.assign({ className: e2 }, r2);
  }
  const so = { boolean: { name: "Z", type: "uint8", size: 1, byteSize: 1, defaultValue: false, isCompatible: (e2) => "boolean" == typeof e2, fromJni: (e2) => !!e2, toJni: (e2) => e2 ? 1 : 0, read: (e2) => e2.readU8(), write(e2, t2) {
    e2.writeU8(t2);
  }, toString() {
    return this.name;
  } }, byte: { name: "B", type: "int8", size: 1, byteSize: 1, defaultValue: 0, isCompatible: (e2) => Number.isInteger(e2) && e2 >= -128 && e2 <= 127, fromJni: mo, toJni: mo, read: (e2) => e2.readS8(), write(e2, t2) {
    e2.writeS8(t2);
  }, toString() {
    return this.name;
  } }, char: { name: "C", type: "uint16", size: 1, byteSize: 2, defaultValue: 0, isCompatible(e2) {
    if ("string" != typeof e2 || 1 !== e2.length) return false;
    const t2 = e2.charCodeAt(0);
    return t2 >= 0 && t2 <= 65535;
  }, fromJni: (e2) => String.fromCharCode(e2), toJni: (e2) => e2.charCodeAt(0), read: (e2) => e2.readU16(), write(e2, t2) {
    e2.writeU16(t2);
  }, toString() {
    return this.name;
  } }, short: { name: "S", type: "int16", size: 1, byteSize: 2, defaultValue: 0, isCompatible: (e2) => Number.isInteger(e2) && e2 >= -32768 && e2 <= 32767, fromJni: mo, toJni: mo, read: (e2) => e2.readS16(), write(e2, t2) {
    e2.writeS16(t2);
  }, toString() {
    return this.name;
  } }, int: { name: "I", type: "int32", size: 1, byteSize: 4, defaultValue: 0, isCompatible: (e2) => Number.isInteger(e2) && e2 >= -2147483648 && e2 <= 2147483647, fromJni: mo, toJni: mo, read: (e2) => e2.readS32(), write(e2, t2) {
    e2.writeS32(t2);
  }, toString() {
    return this.name;
  } }, long: { name: "J", type: "int64", size: 2, byteSize: 8, defaultValue: 0, isCompatible: (e2) => "number" == typeof e2 || e2 instanceof Int64, fromJni: mo, toJni: mo, read: (e2) => e2.readS64(), write(e2, t2) {
    e2.writeS64(t2);
  }, toString() {
    return this.name;
  } }, float: { name: "F", type: "float", size: 1, byteSize: 4, defaultValue: 0, isCompatible: (e2) => "number" == typeof e2, fromJni: mo, toJni: mo, read: (e2) => e2.readFloat(), write(e2, t2) {
    e2.writeFloat(t2);
  }, toString() {
    return this.name;
  } }, double: { name: "D", type: "double", size: 2, byteSize: 8, defaultValue: 0, isCompatible: (e2) => "number" == typeof e2, fromJni: mo, toJni: mo, read: (e2) => e2.readDouble(), write(e2, t2) {
    e2.writeDouble(t2);
  }, toString() {
    return this.name;
  } }, void: { name: "V", type: "void", size: 0, byteSize: 0, defaultValue: void 0, isCompatible: (e2) => void 0 === e2, fromJni() {
  }, toJni: () => NULL, toString() {
    return this.name;
  } } }, lo = new Set(Object.values(so).map((e2) => e2.name));
  function co(e2) {
    const t2 = so[e2];
    return void 0 !== t2 ? t2 : null;
  }
  const uo = [["Z", "boolean"], ["B", "byte"], ["C", "char"], ["D", "double"], ["F", "float"], ["I", "int"], ["J", "long"], ["S", "short"]].reduce((e2, [t2, n2]) => (e2["[" + t2] = function(e3, t3) {
    const n3 = f.prototype, r2 = (i2 = t3, i2.charAt(0).toUpperCase() + i2.slice(1)), o2 = { typeName: t3, newArray: n3["new" + r2 + "Array"], setRegion: n3["set" + r2 + "ArrayRegion"], getElements: n3["get" + r2 + "ArrayElements"], releaseElements: n3["release" + r2 + "ArrayElements"] };
    var i2;
    return { name: e3, type: "pointer", size: 1, defaultValue: NULL, isCompatible: (e4) => function(e5, t4) {
      if (null === e5) return true;
      if (e5 instanceof fo) return e5.$s.typeName === t4;
      if ("object" != typeof e5 || void 0 === e5.length) return false;
      const n4 = co(t4);
      return Array.prototype.every.call(e5, (e6) => n4.isCompatible(e6));
    }(e4, t3), fromJni: (e4, t4, n4) => function(e5, t5, n5, r3) {
      if (e5.isNull()) return null;
      const o3 = co(t5.typeName), i3 = n5.getArrayLength(e5);
      return new fo(e5, t5, o3, i3, n5, r3);
    }(e4, o2, t4, n4), toJni: (e4, t4) => function(e5, t5, n4) {
      if (null === e5) return NULL;
      const r3 = e5.$h;
      if (void 0 !== r3) return r3;
      const o3 = e5.length, i3 = co(t5.typeName), a2 = t5.newArray.call(n4, o3);
      if (a2.isNull()) throw new Error("Unable to construct array");
      if (o3 > 0) {
        const r4 = i3.byteSize, s2 = i3.write, l2 = i3.toJni, c2 = Memory.alloc(o3 * i3.byteSize);
        for (let t6 = 0; t6 !== o3; t6++) s2(c2.add(t6 * r4), l2(e5[t6]));
        t5.setRegion.call(n4, a2, 0, o3, c2), n4.throwIfExceptionPending();
      }
      return a2;
    }(e4, o2, t4) };
  }("[" + t2, n2), e2), {});
  function ho(e2, t2, n2) {
    const r2 = uo[e2];
    if (void 0 !== r2) return r2;
    if (0 !== e2.indexOf("[")) throw new Error("Unsupported type: " + e2);
    let o2 = e2.substring(1);
    const i2 = ao(o2, t2, n2);
    let a2 = 0;
    const s2 = o2.length;
    for (; a2 !== s2 && "[" === o2[a2]; ) a2++;
    o2 = o2.substring(a2), "L" === o2[0] && ";" === o2[o2.length - 1] && (o2 = o2.substring(1, o2.length - 1));
    let l2 = o2.replace(/\./g, "/");
    l2 = lo.has(l2) ? "[".repeat(a2) + l2 : "[".repeat(a2) + "L" + l2 + ";";
    const c2 = "[" + l2;
    return o2 = "[".repeat(a2) + o2, { name: e2.replace(/\./g, "/"), type: "pointer", size: 1, defaultValue: NULL, isCompatible: (e3) => null === e3 || "object" == typeof e3 && void 0 !== e3.length && e3.every(function(e4) {
      return i2.isCompatible(e4);
    }), fromJni(e3, t3, r3) {
      if (e3.isNull()) return null;
      const a3 = [], s3 = t3.getArrayLength(e3);
      for (let n3 = 0; n3 !== s3; n3++) {
        const r4 = t3.getObjectArrayElement(e3, n3);
        try {
          a3.push(i2.fromJni(r4, t3));
        } finally {
          t3.deleteLocalRef(r4);
        }
      }
      try {
        a3.$w = n2.cast(e3, n2.use(c2), r3);
      } catch (t4) {
        n2.use("java.lang.reflect.Array").newInstance(n2.use(o2).class, 0), a3.$w = n2.cast(e3, n2.use(c2), r3);
      }
      return a3.$dispose = po, a3;
    }, toJni(e3, t3) {
      if (null === e3) return NULL;
      if (!(e3 instanceof Array)) throw new Error("Expected an array");
      const r3 = e3.$w;
      if (void 0 !== r3) return r3.$h;
      const a3 = e3.length, s3 = n2.use(o2).$borrowClassHandle(t3);
      try {
        const n3 = t3.newObjectArray(a3, s3.value, NULL);
        t3.throwIfExceptionPending();
        for (let r4 = 0; r4 !== a3; r4++) {
          const o3 = i2.toJni(e3[r4], t3);
          try {
            t3.setObjectArrayElement(n3, r4, o3);
          } finally {
            "pointer" === i2.type && 1 === t3.getObjectRefType(o3) && t3.deleteLocalRef(o3);
          }
          t3.throwIfExceptionPending();
        }
        return n3;
      } finally {
        s3.unref(t3);
      }
    } };
  }
  function po() {
    const e2 = this.length;
    for (let t2 = 0; t2 !== e2; t2++) {
      const e3 = this[t2];
      if (null === e3) continue;
      const n2 = e3.$dispose;
      if (void 0 === n2) break;
      n2.call(e3);
    }
    this.$w.$dispose();
  }
  function fo(e2, t2, n2, r2, o2, i2 = true) {
    if (i2) {
      const t3 = o2.newGlobalRef(e2);
      this.$h = t3, this.$r = Script.bindWeak(this, o2.vm.makeHandleDestructor(t3));
    } else this.$h = e2, this.$r = null;
    return this.$s = t2, this.$t = n2, this.length = r2, new Proxy(this, io);
  }
  function _o(e2) {
    return "L" + e2.replace(/\./g, "/") + ";";
  }
  function mo(e2) {
    return e2;
  }
  io = { has: (e2, t2) => t2 in e2 || null !== e2.tryParseIndex(t2), get(e2, t2, n2) {
    const r2 = e2.tryParseIndex(t2);
    return null === r2 ? e2[t2] : e2.readElement(r2);
  }, set(e2, t2, n2, r2) {
    const o2 = e2.tryParseIndex(t2);
    return null === o2 ? (e2[t2] = n2, true) : (e2.writeElement(o2, n2), true);
  }, ownKeys(e2) {
    const t2 = [], { length: n2 } = e2;
    for (let e3 = 0; e3 !== n2; e3++) {
      const n3 = e3.toString();
      t2.push(n3);
    }
    return t2.push("length"), t2;
  }, getOwnPropertyDescriptor: (e2, t2) => null !== e2.tryParseIndex(t2) ? { writable: true, configurable: true, enumerable: true } : Object.getOwnPropertyDescriptor(e2, t2) }, Object.defineProperties(fo.prototype, { $dispose: { enumerable: true, value() {
    const e2 = this.$r;
    null !== e2 && (this.$r = null, Script.unbindWeak(e2));
  } }, $clone: { value(e2) {
    return new fo(this.$h, this.$s, this.$t, this.length, e2);
  } }, tryParseIndex: { value(e2) {
    if ("symbol" == typeof e2) return null;
    const t2 = parseInt(e2);
    return isNaN(t2) || t2 < 0 || t2 >= this.length ? null : t2;
  } }, readElement: { value(e2) {
    return this.withElements((t2) => {
      const n2 = this.$t;
      return n2.fromJni(n2.read(t2.add(e2 * n2.byteSize)));
    });
  } }, writeElement: { value(e2, t2) {
    const { $h: n2, $s: r2, $t: o2 } = this, i2 = oo.getEnv(), a2 = Memory.alloc(o2.byteSize);
    o2.write(a2, o2.toJni(t2)), r2.setRegion.call(i2, n2, e2, 1, a2);
  } }, withElements: { value(e2) {
    const { $h: t2, $s: n2 } = this, r2 = oo.getEnv(), o2 = n2.getElements.call(r2, t2);
    if (o2.isNull()) throw new Error("Unable to get array elements");
    try {
      return e2(o2);
    } finally {
      n2.releaseElements.call(r2, t2, o2);
    }
  } }, toJSON: { value() {
    const { length: e2, $t: t2 } = this, { byteSize: n2, fromJni: r2, read: o2 } = t2;
    return this.withElements((t3) => {
      const i2 = [];
      for (let a2 = 0; a2 !== e2; a2++) {
        const e3 = r2(o2(t3.add(a2 * n2)));
        i2.push(e3);
      }
      return i2;
    });
  } }, toString: { value() {
    return this.toJSON().toString();
  } } });
  let { ensureClassInitialized: go, makeMethodMangler: bo } = cn;
  const yo = Symbol("PENDING_USE"), vo = "/data/local/tmp", { getCurrentThreadId: wo, pointerSize: Eo } = Process, So = { state: "empty", factories: [], loaders: null, Integer: null };
  let No = null, Lo = null, ko = null, Co = null, jo = null, Mo = null, Io = null, Ro = null, Po = null;
  const Ao = /* @__PURE__ */ new Map();
  class xo {
    static _initialize(e2, t2) {
      No = e2, Lo = t2, ko = "art" === t2.flavor, "jvm" === t2.flavor && (go = Nn, bo = Mn);
    }
    static _disposeAll(e2) {
      So.factories.forEach((t2) => {
        t2._dispose(e2);
      });
    }
    static get(e2) {
      const t2 = function() {
        switch (So.state) {
          case "empty": {
            So.state = "pending";
            const e3 = So.factories[0], t3 = e3.use("java.util.HashMap"), n3 = e3.use("java.lang.Integer");
            So.loaders = t3.$new(), So.Integer = n3;
            const r3 = e3.loader;
            return null !== r3 && Ho(e3, r3), So.state = "ready", So;
          }
          case "pending":
            do {
              Thread.sleep(0.05);
            } while ("pending" === So.state);
            return So;
          case "ready":
            return So;
        }
      }(), n2 = t2.factories[0];
      if (null === e2) return n2;
      const r2 = t2.loaders.get(e2);
      if (null !== r2) {
        const e3 = n2.cast(r2, t2.Integer);
        return t2.factories[e3.intValue()];
      }
      const o2 = new xo();
      return o2.loader = e2, o2.cacheDir = n2.cacheDir, Ho(o2, e2), o2;
    }
    constructor() {
      this.cacheDir = vo, this.codeCacheDir = vo + "/dalvik-cache", this.tempFileNaming = { prefix: "frida", suffix: "" }, this._classes = {}, this._classHandles = new Bn(10, Oo), this._patchedMethods = /* @__PURE__ */ new Set(), this._loader = null, this._types = [{}, {}], So.factories.push(this);
    }
    _dispose(e2) {
      Array.from(this._patchedMethods).forEach((e3) => {
        e3.implementation = null;
      }), this._patchedMethods.clear(), St(), this._classHandles.dispose(e2), this._classes = {};
    }
    get loader() {
      return this._loader;
    }
    set loader(e2) {
      const t2 = null === this._loader && null !== e2;
      this._loader = e2, t2 && "ready" === So.state && this === So.factories[0] && Ho(this, e2);
    }
    use(e2, t2 = {}) {
      const n2 = "skip" !== t2.cache;
      let r2 = n2 ? this._getUsedClass(e2) : void 0;
      if (void 0 === r2) try {
        const t3 = No.getEnv(), { _loader: n3 } = this, o2 = null !== n3 ? function(e3, t4, n4) {
          null === Po && (Ro = n4.vaMethod("pointer", ["pointer"]), Po = t4.loadClass.overload("java.lang.String").handle);
          return n4 = null, function(n5) {
            const r3 = n5.newStringUtf(e3), o3 = wo();
            qo(o3);
            try {
              const e4 = Ro(n5.handle, t4.$h, Po, r3);
              return n5.throwIfExceptionPending(), e4;
            } finally {
              Wo(o3), n5.deleteLocalRef(r3);
            }
          };
        }(e2, n3, t3) : function(e3) {
          const t4 = e3.replace(/\./g, "/");
          return function(e4) {
            const n4 = wo();
            qo(n4);
            try {
              return e4.findClass(t4);
            } finally {
              Wo(n4);
            }
          };
        }(e2);
        r2 = this._make(e2, o2, t3);
      } finally {
        n2 && this._setUsedClass(e2, r2);
      }
      return r2;
    }
    _getUsedClass(e2) {
      let t2;
      for (; (t2 = this._classes[e2]) === yo; ) Thread.sleep(0.05);
      return void 0 === t2 && (this._classes[e2] = yo), t2;
    }
    _setUsedClass(e2, t2) {
      void 0 !== t2 ? this._classes[e2] = t2 : delete this._classes[e2];
    }
    _make(e2, t2, n2) {
      const r2 = function(e3, t3, n3, r3) {
        return To.call(this, e3, t3, n3, r3);
      }, o2 = Object.create(To.prototype, { [Symbol.for("n")]: { value: e2 }, $n: { get() {
        return this[Symbol.for("n")];
      } }, [Symbol.for("C")]: { value: r2 }, $C: { get() {
        return this[Symbol.for("C")];
      } }, [Symbol.for("w")]: { value: null, writable: true }, $w: { get() {
        return this[Symbol.for("w")];
      }, set(e3) {
        this[Symbol.for("w")] = e3;
      } }, [Symbol.for("_s")]: { writable: true }, $_s: { get() {
        return this[Symbol.for("_s")];
      }, set(e3) {
        this[Symbol.for("_s")] = e3;
      } }, [Symbol.for("c")]: { value: [null] }, $c: { get() {
        return this[Symbol.for("c")];
      } }, [Symbol.for("m")]: { value: /* @__PURE__ */ new Map() }, $m: { get() {
        return this[Symbol.for("m")];
      } }, [Symbol.for("l")]: { value: null, writable: true }, $l: { get() {
        return this[Symbol.for("l")];
      }, set(e3) {
        this[Symbol.for("l")] = e3;
      } }, [Symbol.for("gch")]: { value: t2 }, $gch: { get() {
        return this[Symbol.for("gch")];
      } }, [Symbol.for("f")]: { value: this }, $f: { get() {
        return this[Symbol.for("f")];
      } } });
      r2.prototype = o2;
      const i2 = new r2(null);
      o2[Symbol.for("w")] = i2, o2.$w = i2;
      const a2 = i2.$borrowClassHandle(n2);
      try {
        const e3 = a2.value;
        go(n2, e3), o2.$l = zn.build(e3, n2);
      } finally {
        a2.unref(n2);
      }
      return i2;
    }
    retain(e2) {
      const t2 = No.getEnv();
      return e2.$clone(t2);
    }
    cast(e2, t2, n2) {
      const r2 = No.getEnv();
      let o2 = e2.$h;
      void 0 === o2 && (o2 = e2);
      const i2 = t2.$borrowClassHandle(r2);
      try {
        if (!r2.isInstanceOf(o2, i2.value)) throw new Error(`Cast from '${r2.getObjectClassName(o2)}' to '${t2.$n}' isn't possible`);
      } finally {
        i2.unref(r2);
      }
      return new (0, t2.$C)(o2, 1, r2, n2);
    }
    wrap(e2, t2, n2) {
      const r2 = new (0, t2.$C)(e2, 1, n2, false);
      return r2.$r = Script.bindWeak(r2, No.makeHandleDestructor(e2)), r2;
    }
    array(e2, t2) {
      const n2 = No.getEnv(), r2 = co(e2);
      null !== r2 && (e2 = r2.name);
      const o2 = ho("[" + e2, false, this), i2 = o2.toJni(t2, n2);
      return o2.fromJni(i2, n2, true);
    }
    registerClass(e2) {
      const t2 = No.getEnv(), n2 = [];
      try {
        const r2 = this.use("java.lang.Class"), o2 = t2.javaLangReflectMethod(), i2 = t2.vaMethod("pointer", []), a2 = e2.name, s2 = e2.implements || [], l2 = e2.superClass || this.use("java.lang.Object"), c2 = [], d2 = [], u2 = { name: _o(a2), sourceFileName: Qo(a2), superClass: _o(l2.$n), interfaces: s2.map((e3) => _o(e3.$n)), fields: c2, methods: d2 }, h2 = s2.slice();
        s2.forEach((e3) => {
          Array.prototype.slice.call(e3.class.getInterfaces()).forEach((e4) => {
            const t3 = this.cast(e4, r2).getCanonicalName();
            h2.push(this.use(t3));
          });
        });
        const p2 = e2.fields || {};
        Object.getOwnPropertyNames(p2).forEach((e3) => {
          const t3 = this._getType(p2[e3]);
          c2.push([e3, t3.name]);
        });
        const f2 = {}, _2 = {};
        h2.forEach((e3) => {
          const r3 = e3.$borrowClassHandle(t2);
          n2.push(r3);
          const o3 = r3.value;
          e3.$ownMembers.filter((t3) => void 0 !== e3[t3].overloads).forEach((t3) => {
            const n3 = e3[t3], r4 = n3.overloads, i3 = r4.map((e4) => Do(t3, e4.returnType, e4.argumentTypes));
            f2[t3] = [n3, i3, o3], r4.forEach((e4, t4) => {
              const n4 = i3[t4];
              _2[n4] = [e4, o3];
            });
          });
        });
        const m2 = e2.methods || {}, g2 = Object.keys(m2).reduce((e3, t3) => {
          const n3 = m2[t3], r3 = "$init" === t3 ? "<init>" : t3;
          return n3 instanceof Array ? e3.push(...n3.map((e4) => [r3, e4])) : e3.push([r3, n3]), e3;
        }, []), b2 = [];
        g2.forEach(([e3, n3]) => {
          let r3, a3, s3, l3 = 3, c3 = [];
          if ("function" == typeof n3) {
            const d3 = f2[e3];
            if (void 0 !== d3 && Array.isArray(d3)) {
              const [u4, h4, p4] = d3;
              if (h4.length > 1) throw new Error(`More than one overload matching '${e3}': signature must be specified`);
              delete _2[h4[0]];
              const f3 = u4.overloads[0];
              l3 = f3.type, r3 = f3.returnType, a3 = f3.argumentTypes, s3 = n3;
              const m3 = t2.toReflectedMethod(p4, f3.handle, 0), g3 = i2(t2.handle, m3, o2.getGenericExceptionTypes);
              c3 = Ko(t2, g3).map(_o), t2.deleteLocalRef(g3), t2.deleteLocalRef(m3);
            } else r3 = this._getType("void"), a3 = [], s3 = n3;
          } else {
            if (n3.isStatic && (l3 = 2), r3 = this._getType(n3.returnType || "void"), a3 = (n3.argumentTypes || []).map((e4) => this._getType(e4)), s3 = n3.implementation, "function" != typeof s3) throw new Error("Expected a function implementation for method: " + e3);
            const d3 = Do(e3, r3, a3), u4 = _2[d3];
            if (void 0 !== u4) {
              const [e4, n4] = u4;
              delete _2[d3], l3 = e4.type, r3 = e4.returnType, a3 = e4.argumentTypes;
              const s4 = t2.toReflectedMethod(n4, e4.handle, 0), h4 = i2(t2.handle, s4, o2.getGenericExceptionTypes);
              c3 = Ko(t2, h4).map(_o), t2.deleteLocalRef(h4), t2.deleteLocalRef(s4);
            }
          }
          const u3 = r3.name, h3 = a3.map((e4) => e4.name), p3 = "(" + h3.join("") + ")" + u3;
          d2.push([e3, u3, h3, c3, 2 === l3 ? 8 : 0]), b2.push([e3, p3, l3, r3, a3, s3]);
        });
        const y2 = Object.keys(_2);
        if (y2.length > 0) throw new Error("Missing implementation for: " + y2.join(", "));
        const v2 = Go.fromBuffer(function(e3) {
          const t3 = new Kr(), n3 = Object.assign({}, e3);
          return t3.addClass(n3), t3.build();
        }(u2), this);
        try {
          v2.load();
        } finally {
          v2.file.delete();
        }
        const w2 = this.use(e2.name), E2 = g2.length;
        if (E2 > 0) {
          const e3 = 3 * Eo, r3 = Memory.alloc(E2 * e3), o3 = [], i3 = [];
          b2.forEach(([t3, n3, a4, s4, l3, c3], d3) => {
            const u3 = Memory.allocUtf8String(t3), h3 = Memory.allocUtf8String(n3), p3 = Jo(t3, w2, a4, s4, l3, c3);
            r3.add(d3 * e3).writePointer(u3), r3.add(d3 * e3 + Eo).writePointer(h3), r3.add(d3 * e3 + 2 * Eo).writePointer(p3), i3.push(u3, h3), o3.push(p3);
          });
          const a3 = w2.$borrowClassHandle(t2);
          n2.push(a3);
          const s3 = a3.value;
          t2.registerNatives(s3, r3, E2), t2.throwIfExceptionPending(), w2.$nativeMethods = o3;
        }
        return w2;
      } finally {
        n2.forEach((e3) => {
          e3.unref(t2);
        });
      }
    }
    choose(e2, t2) {
      const n2 = No.getEnv(), { flavor: r2 } = Lo;
      if ("jvm" === r2) this._chooseObjectsJvm(e2, n2, t2);
      else if ("art" === r2) {
        const r3 = void 0 === Lo["art::gc::Heap::VisitObjects"];
        if (r3) {
          if (void 0 === Lo["art::gc::Heap::GetInstances"]) return this._chooseObjectsJvm(e2, n2, t2);
        }
        rt(No, n2, (o2) => {
          r3 ? this._chooseObjectsArtPreA12(e2, n2, o2, t2) : this._chooseObjectsArtLegacy(e2, n2, o2, t2);
        });
      } else this._chooseObjectsDalvik(e2, n2, t2);
    }
    _chooseObjectsJvm(e2, t2, n2) {
      const r2 = this.use(e2), { jvmti: o2 } = Lo, i2 = r2.$borrowClassHandle(t2), a2 = int64(i2.value.toString());
      try {
        const e3 = new NativeCallback((e4, t3, n3, r3) => (n3.writeS64(a2), 1), "int", ["int64", "int64", "pointer", "pointer"]);
        o2.iterateOverInstancesOfClass(i2.value, 3, e3, i2.value);
        const s2 = Memory.alloc(8);
        s2.writeS64(a2);
        const l2 = Memory.alloc(4), c2 = Memory.alloc(Eo);
        o2.getObjectsWithTags(1, s2, l2, c2, NULL);
        const d2 = l2.readS32(), u2 = c2.readPointer(), h2 = [];
        for (let e4 = 0; e4 !== d2; e4++) h2.push(u2.add(e4 * Eo).readPointer());
        o2.deallocate(u2);
        try {
          for (const e4 of h2) {
            const t3 = this.cast(e4, r2);
            if ("stop" === n2.onMatch(t3)) break;
          }
          n2.onComplete();
        } finally {
          h2.forEach((e4) => {
            t2.deleteLocalRef(e4);
          });
        }
      } finally {
        i2.unref(t2);
      }
    }
    _chooseObjectsArtPreA12(e2, t2, n2, r2) {
      const o2 = this.use(e2), i2 = rn.$new(n2, No);
      let a2;
      const s2 = o2.$borrowClassHandle(t2);
      try {
        const e3 = Lo["art::JavaVMExt::DecodeGlobal"](Lo.vm, n2, s2.value);
        a2 = i2.newHandle(e3);
      } finally {
        s2.unref(t2);
      }
      const l2 = Kt.$new();
      Lo["art::gc::Heap::GetInstances"](Lo.artHeap, i2, a2, 0, l2);
      const c2 = l2.handles.map((e3) => t2.newGlobalRef(e3));
      l2.$delete(), i2.$delete();
      try {
        for (const e3 of c2) {
          const t3 = this.cast(e3, o2);
          if ("stop" === r2.onMatch(t3)) break;
        }
        r2.onComplete();
      } finally {
        c2.forEach((e3) => {
          t2.deleteGlobalRef(e3);
        });
      }
    }
    _chooseObjectsArtLegacy(e2, t2, n2, r2) {
      const o2 = this.use(e2), i2 = [], a2 = Lo["art::JavaVMExt::AddGlobalRef"], s2 = Lo.vm;
      let l2;
      const c2 = o2.$borrowClassHandle(t2);
      try {
        l2 = Lo["art::JavaVMExt::DecodeGlobal"](s2, n2, c2.value).toInt32();
      } finally {
        c2.unref(t2);
      }
      const d2 = sn(l2, (e3) => {
        i2.push(a2(s2, n2, e3));
      });
      Lo["art::gc::Heap::VisitObjects"](Lo.artHeap, d2, NULL);
      try {
        for (const e3 of i2) {
          const t3 = this.cast(e3, o2);
          if ("stop" === r2.onMatch(t3)) break;
        }
      } finally {
        i2.forEach((e3) => {
          t2.deleteGlobalRef(e3);
        });
      }
      r2.onComplete();
    }
    _chooseObjectsDalvik(e2, t2, n2) {
      const r2 = this.use(e2);
      if (null === Lo.addLocalReference) {
        const e3 = Process.getModuleByName("libdvm.so");
        let t3;
        switch (Process.arch) {
          case "arm":
            t3 = "2d e9 f0 41 05 46 15 4e 0c 46 7e 44 11 b3 43 68";
            break;
          case "ia32":
            t3 = "8d 64 24 d4 89 5c 24 1c 89 74 24 20 e8 ?? ?? ?? ?? ?? ?? ?? ?? ?? ?? 85 d2";
        }
        Memory.scan(e3.base, e3.size, t3, { onMatch: (e4, t4) => {
          let n3;
          if ("arm" === Process.arch) e4 = e4.or(1), n3 = new NativeFunction(e4, "pointer", ["pointer", "pointer"]);
          else {
            const t5 = Memory.alloc(Process.pageSize);
            Memory.patchCode(t5, 16, (n4) => {
              const r3 = new X86Writer(n4, { pc: t5 });
              r3.putMovRegRegOffsetPtr("eax", "esp", 4), r3.putMovRegRegOffsetPtr("edx", "esp", 8), r3.putJmpAddress(e4), r3.flush();
            }), n3 = new NativeFunction(t5, "pointer", ["pointer", "pointer"]), n3._thunk = t5;
          }
          return Lo.addLocalReference = n3, No.perform((e5) => {
            o2(this, e5);
          }), "stop";
        }, onError(e4) {
        }, onComplete() {
          null === Lo.addLocalReference && n2.onComplete();
        } });
      } else o2(this, t2);
      function o2(e3, t3) {
        const { DVM_JNI_ENV_OFFSET_SELF: o3 } = cn, i2 = t3.handle.add(o3).readPointer();
        let a2;
        const s2 = r2.$borrowClassHandle(t3);
        try {
          a2 = Lo.dvmDecodeIndirectRef(i2, s2.value);
        } finally {
          s2.unref(t3);
        }
        const l2 = a2.toMatchPattern(), c2 = Lo.dvmHeapSourceGetBase(), d2 = Lo.dvmHeapSourceGetLimit().sub(c2).toInt32();
        Memory.scan(c2, d2, l2, { onMatch: (t4, i3) => {
          Lo.dvmIsValidObject(t4) && No.perform((i4) => {
            const a3 = i4.handle.add(o3).readPointer();
            let s3;
            const l3 = Lo.addLocalReference(a3, t4);
            try {
              s3 = e3.cast(l3, r2);
            } finally {
              i4.deleteLocalRef(l3);
            }
            if ("stop" === n2.onMatch(s3)) return "stop";
          });
        }, onError(e4) {
        }, onComplete() {
          n2.onComplete();
        } });
      }
    }
    openClassFile(e2) {
      return new Go(e2, null, this);
    }
    _getType(e2, t2 = true) {
      return ao(e2, t2, this);
    }
  }
  function To(e2, t2, n2, r2 = true) {
    if (null !== e2) if (r2) {
      const t3 = n2.newGlobalRef(e2);
      this.$h = t3, this.$r = Script.bindWeak(this, No.makeHandleDestructor(t3));
    } else this.$h = e2, this.$r = null;
    else this.$h = null, this.$r = null;
    return this.$t = t2, new Proxy(this, Co);
  }
  function Uo(e2, t2) {
    this.value = t2.newGlobalRef(e2), t2.deleteLocalRef(e2), this.refs = 1;
  }
  function Oo(e2, t2) {
    e2.unref(t2);
  }
  function Fo(e2) {
    const t2 = /* @__PURE__ */ function() {
      const e3 = function() {
        return e3.invoke(this, arguments);
      };
      return e3;
    }();
    return Object.setPrototypeOf(t2, jo), t2._o = e2, t2;
  }
  function Do(e2, t2, n2) {
    return `${t2.className} ${e2}(${n2.map((e3) => e3.className).join(", ")})`;
  }
  function zo(e2) {
    const t2 = e2._o;
    t2.length > 1 && Vo(t2[0].methodName, t2, "has more than one overload, use .overload(<signature>) to choose from:");
  }
  function Vo(e2, t2, n2) {
    const r2 = t2.slice().sort((e3, t3) => e3.argumentTypes.length - t3.argumentTypes.length).map((e3) => e3.argumentTypes.length > 0 ? ".overload('" + e3.argumentTypes.map((e4) => e4.className).join("', '") + "')" : ".overload()");
    throw new Error(`${e2}(): ${n2}
	${r2.join("\n	")}`);
  }
  function $o(e2, t2, n2, r2, o2, i2, a2, s2) {
    const l2 = o2.type, c2 = i2.map((e3) => e3.type);
    let d2, u2;
    return null === a2 && (a2 = No.getEnv()), 3 === n2 ? (d2 = a2.vaMethod(l2, c2, s2), u2 = a2.nonvirtualVaMethod(l2, c2, s2)) : 2 === n2 ? (d2 = a2.staticVaMethod(l2, c2, s2), u2 = d2) : (d2 = a2.constructor(c2, s2), u2 = d2), function(e3) {
      const t3 = /* @__PURE__ */ function() {
        const e4 = function() {
          return e4.invoke(this, arguments);
        };
        return e4;
      }();
      return Object.setPrototypeOf(t3, Mo), t3._p = e3, t3;
    }([e2, t2, n2, r2, o2, i2, d2, u2]);
  }
  function Jo(e2, t2, n2, r2, o2, i2, a2 = null) {
    const s2 = /* @__PURE__ */ new Set(), l2 = (c2 = [e2, t2, n2, r2, o2, i2, a2, s2], function() {
      return function(e3, t3) {
        const n3 = new f(e3[0], No), [r3, o3, i3, a3, s3, l3, c3, d3] = t3, u2 = [];
        let h2;
        h2 = 3 === i3 ? new (0, o3.$C)(e3[1], 1, n3, false) : o3;
        const p2 = wo();
        n3.pushLocalFrame(3);
        let _2 = true;
        No.link(p2, n3);
        try {
          let t4;
          d3.add(p2), t4 = null !== c3 && Ao.has(p2) ? c3 : l3;
          const o4 = [], i4 = e3.length - 2;
          for (let t5 = 0; t5 !== i4; t5++) {
            const r4 = s3[t5].fromJni(e3[2 + t5], n3, false);
            o4.push(r4), u2.push(r4);
          }
          const f2 = t4.apply(h2, o4);
          if (!a3.isCompatible(f2)) throw new Error(`Implementation for ${r3} expected return value compatible with ${a3.className}`);
          let m2 = a3.toJni(f2, n3);
          return "pointer" === a3.type && (m2 = n3.popLocalFrame(m2), _2 = false, u2.push(f2)), m2;
        } catch (e4) {
          const t4 = e4.$h;
          return void 0 !== t4 ? n3.throw(t4) : Script.nextTick(() => {
            throw e4;
          }), a3.defaultValue;
        } finally {
          No.unlink(p2), _2 && n3.popLocalFrame(NULL), d3.delete(p2), u2.forEach((e4) => {
            if (null === e4) return;
            const t4 = e4.$dispose;
            void 0 !== t4 && t4.call(e4);
          });
        }
      }(arguments, c2);
    });
    var c2;
    const d2 = new NativeCallback(l2, r2.type, ["pointer", "pointer"].concat(o2.map((e3) => e3.type)));
    return d2._c = s2, d2;
  }
  function Bo(e2) {
    this._p = e2;
  }
  Co = { has: (e2, t2) => t2 in e2 || e2.$has(t2), get(e2, t2, n2) {
    if ("string" != typeof t2 || t2.startsWith("$") || "class" === t2) return e2[t2];
    const r2 = e2.$find(t2);
    return null !== r2 ? r2(n2) : e2[t2];
  }, set: (e2, t2, n2, r2) => (e2[t2] = n2, true), ownKeys: (e2) => e2.$list(), getOwnPropertyDescriptor: (e2, t2) => Object.prototype.hasOwnProperty.call(e2, t2) ? Object.getOwnPropertyDescriptor(e2, t2) : { writable: false, configurable: true, enumerable: true } }, Object.defineProperties(To.prototype, { [Symbol.for("new")]: { enumerable: false, get() {
    return this.$getCtor("allocAndInit");
  } }, $new: { enumerable: true, get() {
    return this[Symbol.for("new")];
  } }, [Symbol.for("alloc")]: { enumerable: false, value() {
    const e2 = No.getEnv(), t2 = this.$borrowClassHandle(e2);
    try {
      const n2 = e2.allocObject(t2.value);
      return this.$f.cast(n2, this);
    } finally {
      t2.unref(e2);
    }
  } }, $alloc: { enumerable: true, get() {
    return this[Symbol.for("alloc")];
  } }, [Symbol.for("init")]: { enumerable: false, get() {
    return this.$getCtor("initOnly");
  } }, $init: { enumerable: true, get() {
    return this[Symbol.for("init")];
  } }, [Symbol.for("dispose")]: { enumerable: false, value() {
    const e2 = this.$r;
    null !== e2 && (this.$r = null, Script.unbindWeak(e2)), null !== this.$h && (this.$h = void 0);
  } }, $dispose: { enumerable: true, get() {
    return this[Symbol.for("dispose")];
  } }, [Symbol.for("clone")]: { enumerable: false, value(e2) {
    return new (0, this.$C)(this.$h, this.$t, e2);
  } }, $clone: { value(e2) {
    return this[Symbol.for("clone")](e2);
  } }, [Symbol.for("class")]: { enumerable: false, get() {
    const e2 = No.getEnv(), t2 = this.$borrowClassHandle(e2);
    try {
      const e3 = this.$f;
      return e3.cast(t2.value, e3.use("java.lang.Class"));
    } finally {
      t2.unref(e2);
    }
  } }, class: { enumerable: true, get() {
    return this[Symbol.for("class")];
  } }, [Symbol.for("className")]: { enumerable: false, get() {
    const e2 = this.$h;
    return null === e2 ? this.$n : No.getEnv().getObjectClassName(e2);
  } }, $className: { enumerable: true, get() {
    return this[Symbol.for("className")];
  } }, [Symbol.for("ownMembers")]: { enumerable: false, get() {
    return this.$l.list();
  } }, $ownMembers: { enumerable: true, get() {
    return this[Symbol.for("ownMembers")];
  } }, [Symbol.for("super")]: { enumerable: false, get() {
    const e2 = No.getEnv();
    return new (0, this.$s.$C)(this.$h, 2, e2);
  } }, $super: { enumerable: true, get() {
    return this[Symbol.for("super")];
  } }, [Symbol.for("s")]: { enumerable: false, get() {
    const e2 = Object.getPrototypeOf(this);
    let t2 = e2.$_s;
    if (void 0 === t2) {
      const r2 = No.getEnv(), o2 = this.$borrowClassHandle(r2);
      try {
        const i2 = r2.getSuperclass(o2.value);
        if (i2.isNull()) t2 = null;
        else try {
          const o3 = r2.getClassName(i2), a2 = e2.$f;
          if (t2 = a2._getUsedClass(o3), void 0 === t2) try {
            const e3 = (n2 = this, function(e4) {
              const t3 = n2.$borrowClassHandle(e4);
              try {
                return e4.getSuperclass(t3.value);
              } finally {
                t3.unref(e4);
              }
            });
            t2 = a2._make(o3, e3, r2);
          } finally {
            a2._setUsedClass(o3, t2);
          }
        } finally {
          r2.deleteLocalRef(i2);
        }
      } finally {
        o2.unref(r2);
      }
      e2.$_s = t2;
    }
    var n2;
    return t2;
  } }, $s: { get() {
    return this[Symbol.for("s")];
  } }, [Symbol.for("isSameObject")]: { enumerable: false, value(e2) {
    return No.getEnv().isSameObject(e2.$h, this.$h);
  } }, $isSameObject: { value(e2) {
    return this[Symbol.for("isSameObject")](e2);
  } }, [Symbol.for("getCtor")]: { enumerable: false, value(e2) {
    const t2 = this.$c;
    let n2 = t2[0];
    if (null === n2) {
      const e3 = No.getEnv(), r2 = this.$borrowClassHandle(e3);
      try {
        n2 = function(e4, t3, n3) {
          const { $n: r3, $f: o2 } = t3, i2 = function(e5) {
            return e5.slice(e5.lastIndexOf(".") + 1);
          }(r3), a2 = n3.javaLangClass(), s2 = n3.javaLangReflectConstructor(), l2 = n3.vaMethod("pointer", []), c2 = n3.vaMethod("uint8", []), d2 = [], u2 = [], h2 = o2._getType(r3, false), p2 = o2._getType("void", false), f2 = l2(n3.handle, e4, a2.getDeclaredConstructors);
          try {
            const r4 = n3.getArrayLength(f2);
            if (0 !== r4) for (let e5 = 0; e5 !== r4; e5++) {
              let r5, a3;
              const c3 = n3.getObjectArrayElement(f2, e5);
              try {
                r5 = n3.fromReflectedMethod(c3), a3 = l2(n3.handle, c3, s2.getGenericParameterTypes);
              } finally {
                n3.deleteLocalRef(c3);
              }
              let _2;
              try {
                _2 = Ko(n3, a3).map((e6) => o2._getType(e6));
              } finally {
                n3.deleteLocalRef(a3);
              }
              d2.push($o(i2, t3, 1, r5, h2, _2, n3)), u2.push($o(i2, t3, 3, r5, p2, _2, n3));
            }
            else {
              if (c2(n3.handle, e4, a2.isInterface)) throw new Error("cannot instantiate an interface");
              const r5 = n3.javaLangObject(), o3 = n3.getMethodId(r5, "<init>", "()V");
              d2.push($o(i2, t3, 1, o3, h2, [], n3)), u2.push($o(i2, t3, 3, o3, p2, [], n3));
            }
          } finally {
            n3.deleteLocalRef(f2);
          }
          if (0 === u2.length) throw new Error("no supported overloads");
          return { allocAndInit: Fo(d2), initOnly: Fo(u2) };
        }(r2.value, this.$w, e3), t2[0] = n2;
      } finally {
        r2.unref(e3);
      }
    }
    return n2[e2];
  } }, $getCtor: { value(e2) {
    return this[Symbol.for("getCtor")](e2);
  } }, [Symbol.for("borrowClassHandle")]: { enumerable: false, value(e2) {
    const t2 = this.$n, n2 = this.$f._classHandles;
    let r2 = n2.get(t2);
    return void 0 === r2 && (r2 = new Uo(this.$gch(e2), e2), n2.set(t2, r2, e2)), r2.ref();
  } }, $borrowClassHandle: { value(e2) {
    return this[Symbol.for("borrowClassHandle")](e2);
  } }, [Symbol.for("copyClassHandle")]: { enumerable: false, value(e2) {
    const t2 = this.$borrowClassHandle(e2);
    try {
      return e2.newLocalRef(t2.value);
    } finally {
      t2.unref(e2);
    }
  } }, $copyClassHandle: { value(e2) {
    return this[Symbol.for("copyClassHandle")](e2);
  } }, [Symbol.for("getHandle")]: { enumerable: false, value(e2) {
    const t2 = this.$h;
    if (void 0 === t2) throw new Error("Wrapper is disposed; perhaps it was borrowed from a hook instead of calling Java.retain() to make a long-lived wrapper?");
    return t2;
  } }, $getHandle: { value(e2) {
    return this[Symbol.for("getHandle")](e2);
  } }, [Symbol.for("list")]: { enumerable: false, value() {
    const e2 = this.$s, t2 = null !== e2 ? e2.$list() : [], n2 = this.$l;
    return Array.from(new Set(t2.concat(n2.list())));
  } }, $list: { get() {
    return this[Symbol.for("list")];
  } }, [Symbol.for("has")]: { enumerable: false, value(e2) {
    if (this.$m.has(e2)) return true;
    if (this.$l.has(e2)) return true;
    const t2 = this.$s;
    return !(null === t2 || !t2.$has(e2));
  } }, $has: { value(e2) {
    return this[Symbol.for("has")](e2);
  } }, [Symbol.for("find")]: { enumerable: false, value(e2) {
    const t2 = this.$m;
    let n2 = t2.get(e2);
    if (void 0 !== n2) return n2;
    const r2 = this.$l.find(e2);
    if (null !== r2) {
      const o3 = No.getEnv(), i2 = this.$borrowClassHandle(o3);
      try {
        n2 = function(e3, t3, n3, r3, o4) {
          if (t3.startsWith("m")) return function(e4, t4, n4, r4, o5) {
            const { $f: i3 } = r4, a2 = t4.split(":").slice(1), s2 = o5.javaLangReflectMethod(), l2 = o5.vaMethod("pointer", []), c2 = o5.vaMethod("uint8", []), d2 = a2.map((t5) => {
              const a3 = "s" === t5[0] ? 2 : 3, d3 = ptr(t5.substr(1));
              let u3;
              const h2 = [], p2 = o5.toReflectedMethod(n4, d3, 2 === a3 ? 1 : 0);
              try {
                const e5 = !!c2(o5.handle, p2, s2.isVarArgs), t6 = l2(o5.handle, p2, s2.getGenericReturnType);
                o5.throwIfExceptionPending();
                try {
                  u3 = i3._getType(o5.getTypeName(t6));
                } finally {
                  o5.deleteLocalRef(t6);
                }
                const n5 = l2(o5.handle, p2, s2.getParameterTypes);
                try {
                  const t7 = o5.getArrayLength(n5);
                  for (let r5 = 0; r5 !== t7; r5++) {
                    const a4 = o5.getObjectArrayElement(n5, r5);
                    let s3;
                    try {
                      s3 = e5 && r5 === t7 - 1 ? o5.getArrayTypeName(a4) : o5.getTypeName(a4);
                    } finally {
                      o5.deleteLocalRef(a4);
                    }
                    const l3 = i3._getType(s3);
                    h2.push(l3);
                  }
                } finally {
                  o5.deleteLocalRef(n5);
                }
              } catch (e5) {
                return null;
              } finally {
                o5.deleteLocalRef(p2);
              }
              return $o(e4, r4, a3, d3, u3, h2, o5);
            }).filter((e5) => null !== e5);
            if (0 === d2.length) throw new Error("No supported overloads");
            "valueOf" === e4 && function(e5) {
              const { holder: t5, type: n5 } = e5[0], r5 = e5.some((e6) => e6.type === n5 && 0 === e6.argumentTypes.length);
              if (r5) return;
              e5.push(function(e6) {
                const t6 = /* @__PURE__ */ function() {
                  const e7 = function() {
                    return this;
                  };
                  return e7;
                }();
                return Object.setPrototypeOf(t6, Io), t6._p = e6, t6;
              }([t5, n5]));
            }(d2);
            const u2 = Fo(d2);
            return function(e5) {
              return u2;
            };
          }(e3, t3, n3, r3, o4);
          return function(e4, t4, n4, r4, o5) {
            const i3 = "s" === t4[2] ? 1 : 2, a2 = ptr(t4.substr(3)), { $f: s2 } = r4;
            let l2;
            const c2 = o5.toReflectedField(n4, a2, 1 === i3 ? 1 : 0);
            try {
              l2 = o5.vaMethod("pointer", [])(o5.handle, c2, o5.javaLangReflectField().getGenericType), o5.throwIfExceptionPending();
            } finally {
              o5.deleteLocalRef(c2);
            }
            let d2, u2, h2;
            try {
              d2 = s2._getType(o5.getTypeName(l2));
            } finally {
              o5.deleteLocalRef(l2);
            }
            const p2 = d2.type;
            1 === i3 ? (u2 = o5.getStaticField(p2), h2 = o5.setStaticField(p2)) : (u2 = o5.getField(p2), h2 = o5.setField(p2));
            return f2 = [i3, d2, a2, u2, h2], function(e5) {
              return new Bo([e5].concat(f2));
            };
            var f2;
          }(0, t3, n3, r3, o4);
        }(e2, r2, i2.value, this.$w, o3);
      } finally {
        i2.unref(o3);
      }
      return t2.set(e2, n2), n2;
    }
    const o2 = this.$s;
    return null !== o2 ? o2.$find(e2) : null;
  } }, $find: { value(e2) {
    return this[Symbol.for("find")](e2);
  } }, [Symbol.for("toJSON")]: { enumerable: false, value() {
    const e2 = this.$n;
    if (null === this.$h) return `<class: ${e2}>`;
    const t2 = this.$className;
    return e2 === t2 ? `<instance: ${e2}>` : `<instance: ${e2}, $className: ${t2}>`;
  } }, toJSON: { get() {
    return this[Symbol.for("toJSON")];
  } } }), Uo.prototype.ref = function() {
    return this.refs++, this;
  }, Uo.prototype.unref = function(e2) {
    0 === --this.refs && e2.deleteGlobalRef(this.value);
  }, jo = Object.create(Function.prototype, { overloads: { enumerable: true, get() {
    return this._o;
  } }, overload: { value(...e2) {
    const t2 = this._o, n2 = e2.length, r2 = e2.join(":");
    for (let e3 = 0; e3 !== t2.length; e3++) {
      const o2 = t2[e3], { argumentTypes: i2 } = o2;
      if (i2.length !== n2) continue;
      if (i2.map((e4) => e4.className).join(":") === r2) return o2;
    }
    Vo(this.methodName, this.overloads, "specified argument types do not match any of:");
  } }, methodName: { enumerable: true, get() {
    return this._o[0].methodName;
  } }, holder: { enumerable: true, get() {
    return this._o[0].holder;
  } }, type: { enumerable: true, get() {
    return this._o[0].type;
  } }, handle: { enumerable: true, get() {
    return zo(this), this._o[0].handle;
  } }, implementation: { enumerable: true, get() {
    return zo(this), this._o[0].implementation;
  }, set(e2) {
    zo(this), this._o[0].implementation = e2;
  } }, returnType: { enumerable: true, get() {
    return zo(this), this._o[0].returnType;
  } }, argumentTypes: { enumerable: true, get() {
    return zo(this), this._o[0].argumentTypes;
  } }, canInvokeWith: { enumerable: true, get(e2) {
    return zo(this), this._o[0].canInvokeWith;
  } }, clone: { enumerable: true, value(e2) {
    return zo(this), this._o[0].clone(e2);
  } }, invoke: { value(e2, t2) {
    const n2 = this._o, r2 = null !== e2.$h;
    for (let o2 = 0; o2 !== n2.length; o2++) {
      const i2 = n2[o2];
      if (i2.canInvokeWith(t2)) {
        if (3 === i2.type && !r2) {
          const t3 = this.methodName;
          if ("toString" === t3) return `<class: ${e2.$n}>`;
          throw new Error(t3 + ": cannot call instance method without an instance");
        }
        return i2.apply(e2, t2);
      }
    }
    if ("toString" === this.methodName) return `<class: ${e2.$n}>`;
    Vo(this.methodName, this.overloads, "argument types do not match any of:");
  } } }), Mo = Object.create(Function.prototype, { methodName: { enumerable: true, get() {
    return this._p[0];
  } }, holder: { enumerable: true, get() {
    return this._p[1];
  } }, type: { enumerable: true, get() {
    return this._p[2];
  } }, handle: { enumerable: true, get() {
    return this._p[3];
  } }, implementation: { enumerable: true, get() {
    const e2 = this._r;
    return void 0 !== e2 ? e2 : null;
  }, set(e2) {
    const t2 = this._p, n2 = t2[1];
    if (1 === t2[2]) throw new Error("Reimplementing $new is not possible; replace implementation of $init instead");
    const r2 = this._r;
    if (void 0 !== r2) {
      n2.$f._patchedMethods.delete(this);
      r2._m.revert(No), this._r = void 0;
    }
    if (null !== e2) {
      const [r3, o2, i2, a2, s2, l2] = t2, c2 = Jo(r3, o2, i2, s2, l2, e2, this), d2 = bo(a2);
      c2._m = d2, this._r = c2, d2.replace(c2, 3 === i2, l2, No, Lo), n2.$f._patchedMethods.add(this);
    }
  } }, returnType: { enumerable: true, get() {
    return this._p[4];
  } }, argumentTypes: { enumerable: true, get() {
    return this._p[5];
  } }, canInvokeWith: { enumerable: true, value(e2) {
    const t2 = this._p[5];
    return e2.length === t2.length && t2.every((t3, n2) => t3.isCompatible(e2[n2]));
  } }, clone: { enumerable: true, value(e2) {
    return $o(...this._p.slice(0, 6), null, e2);
  } }, invoke: { value(e2, t2) {
    const n2 = No.getEnv(), r2 = this._p, o2 = r2[2], i2 = r2[4], a2 = r2[5], s2 = this._r, l2 = 3 === o2, c2 = t2.length, d2 = 2 + c2;
    n2.pushLocalFrame(d2);
    let u2 = null;
    try {
      let o3, d3;
      l2 ? o3 = e2.$getHandle() : (u2 = e2.$borrowClassHandle(n2), o3 = u2.value);
      let h2 = e2.$t;
      if (void 0 === s2) d3 = r2[3];
      else {
        if (d3 = s2._m.resolveTarget(e2, l2, n2, Lo), ko) {
          s2._c.has(wo()) && (h2 = 2);
        }
      }
      const p2 = [n2.handle, o3, d3];
      for (let e3 = 0; e3 !== c2; e3++) p2.push(a2[e3].toJni(t2[e3], n2));
      let f2;
      1 === h2 ? f2 = r2[6] : (f2 = r2[7], l2 && p2.splice(2, 0, e2.$copyClassHandle(n2)));
      const _2 = f2.apply(null, p2);
      return n2.throwIfExceptionPending(), i2.fromJni(_2, n2, true);
    } finally {
      null !== u2 && u2.unref(n2), n2.popLocalFrame(NULL);
    }
  } }, toString: { enumerable: true, value() {
    return `function ${this.methodName}(${this.argumentTypes.map((e2) => e2.className).join(", ")}): ${this.returnType.className}`;
  } } }), Io = Object.create(Function.prototype, { methodName: { enumerable: true, get: () => "valueOf" }, holder: { enumerable: true, get() {
    return this._p[0];
  } }, type: { enumerable: true, get() {
    return this._p[1];
  } }, handle: { enumerable: true, get: () => NULL }, implementation: { enumerable: true, get: () => null, set(e2) {
  } }, returnType: { enumerable: true, get() {
    const e2 = this.holder;
    return e2.$f.use(e2.$n);
  } }, argumentTypes: { enumerable: true, get: () => [] }, canInvokeWith: { enumerable: true, value: (e2) => 0 === e2.length }, clone: { enumerable: true, value(e2) {
    throw new Error("Invalid operation");
  } } }), Object.defineProperties(Bo.prototype, { value: { enumerable: true, get() {
    const [e2, t2, n2, r2, o2] = this._p, i2 = No.getEnv();
    i2.pushLocalFrame(4);
    let a2 = null;
    try {
      let s2;
      if (2 === t2) {
        if (s2 = e2.$getHandle(), null === s2) throw new Error("Cannot access an instance field without an instance");
      } else a2 = e2.$borrowClassHandle(i2), s2 = a2.value;
      const l2 = o2(i2.handle, s2, r2);
      return i2.throwIfExceptionPending(), n2.fromJni(l2, i2, true);
    } finally {
      null !== a2 && a2.unref(i2), i2.popLocalFrame(NULL);
    }
  }, set(e2) {
    const [t2, n2, r2, o2, , i2] = this._p, a2 = No.getEnv();
    a2.pushLocalFrame(4);
    let s2 = null;
    try {
      let l2;
      if (2 === n2) {
        if (l2 = t2.$getHandle(), null === l2) throw new Error("Cannot access an instance field without an instance");
      } else s2 = t2.$borrowClassHandle(a2), l2 = s2.value;
      if (!r2.isCompatible(e2)) throw new Error(`Expected value compatible with ${r2.className}`);
      const c2 = r2.toJni(e2, a2);
      i2(a2.handle, l2, o2, c2), a2.throwIfExceptionPending();
    } finally {
      null !== s2 && s2.unref(a2), a2.popLocalFrame(NULL);
    }
  } }, holder: { enumerable: true, get() {
    return this._p[0];
  } }, fieldType: { enumerable: true, get() {
    return this._p[1];
  } }, fieldReturnType: { enumerable: true, get() {
    return this._p[2];
  } }, toString: { enumerable: true, value() {
    const e2 = `Java.Field{holder: ${this.holder}, fieldType: ${this.fieldType}, fieldReturnType: ${this.fieldReturnType}, value: ${this.value}}`;
    if (e2.length < 200) return e2;
    return `Java.Field{
	holder: ${this.holder},
	fieldType: ${this.fieldType},
	fieldReturnType: ${this.fieldReturnType},
	value: ${this.value},
}`.split("\n").map((e3) => e3.length > 200 ? e3.slice(0, e3.indexOf(" ") + 1) + "...," : e3).join("\n");
  } } });
  class Go {
    static fromBuffer(e2, t2) {
      const n2 = Zo(t2), r2 = n2.getCanonicalPath().toString(), o2 = new File(r2, "w");
      return o2.write(e2.buffer), o2.close(), function(e3, t3) {
        const n3 = t3.use("java.io.File"), r3 = n3.$new(e3);
        r3.setWritable(false, false);
      }(r2, t2), new Go(r2, n2, t2);
    }
    constructor(e2, t2, n2) {
      this.path = e2, this.file = t2, this._factory = n2;
    }
    load() {
      const { _factory: e2 } = this, { codeCacheDir: t2 } = e2, n2 = e2.use("dalvik.system.DexClassLoader"), r2 = e2.use("java.io.File");
      let o2 = this.file;
      if (null === o2 && (o2 = e2.use("java.io.File").$new(this.path)), !o2.exists()) throw new Error("File not found");
      r2.$new(t2).mkdirs(), e2.loader = n2.$new(o2.getCanonicalPath(), t2, null, e2.loader), No.preventDetachDueToClassLoader();
    }
    getClassNames() {
      const { _factory: e2 } = this, t2 = e2.use("dalvik.system.DexFile"), n2 = Zo(e2), r2 = [], o2 = t2.loadDex(this.path, n2.getCanonicalPath(), 0).entries();
      for (; o2.hasMoreElements(); ) r2.push(o2.nextElement().toString());
      return r2;
    }
  }
  function Zo(e2) {
    const { cacheDir: t2, tempFileNaming: n2 } = e2, r2 = e2.use("java.io.File"), o2 = r2.$new(t2);
    return o2.mkdirs(), r2.createTempFile(n2.prefix, n2.suffix + ".dex", o2);
  }
  function Ho(e2, t2) {
    const { factories: n2, loaders: r2, Integer: o2 } = So, i2 = o2.$new(n2.indexOf(e2));
    r2.put(t2, i2);
    for (let e3 = t2.getParent(); null !== e3 && !r2.containsKey(e3); e3 = e3.getParent()) r2.put(e3, i2);
  }
  function qo(e2) {
    let t2 = Ao.get(e2);
    void 0 === t2 && (t2 = 0), t2++, Ao.set(e2, t2);
  }
  function Wo(e2) {
    let t2 = Ao.get(e2);
    if (void 0 === t2) throw new Error(`Thread ${e2} is not ignored`);
    t2--, 0 === t2 ? Ao.delete(e2) : Ao.set(e2, t2);
  }
  function Ko(e2, t2) {
    const n2 = [], r2 = e2.getArrayLength(t2);
    for (let o2 = 0; o2 !== r2; o2++) {
      const r3 = e2.getObjectArrayElement(t2, o2);
      try {
        n2.push(e2.getTypeName(r3));
      } finally {
        e2.deleteLocalRef(r3);
      }
    }
    return n2;
  }
  function Qo(e2) {
    const t2 = e2.split(".");
    return t2[t2.length - 1] + ".java";
  }
  const Xo = Process.pointerSize;
  function Yo(e2, t2) {
    const n2 = e2.use("android.os.Process");
    e2.loader = t2.getClassLoader(), n2.myUid() === n2.SYSTEM_UID.value ? (e2.cacheDir = "/data/system", e2.codeCacheDir = "/data/dalvik-cache") : "getCodeCacheDir" in t2 ? (e2.cacheDir = t2.getCacheDir().getCanonicalPath(), e2.codeCacheDir = t2.getCodeCacheDir().getCanonicalPath()) : (e2.cacheDir = t2.getFilesDir().getCanonicalPath(), e2.codeCacheDir = t2.getCacheDir().getCanonicalPath());
  }
  function ei(e2, t2) {
    const n2 = e2.use("java.io.File");
    e2.loader = t2.getClassLoader();
    const r2 = n2.$new(t2.getDataDir()).getCanonicalPath();
    e2.cacheDir = r2, e2.codeCacheDir = r2 + "/cache";
  }
  const ti = new class {
    ACC_PUBLIC = 1;
    ACC_PRIVATE = 2;
    ACC_PROTECTED = 4;
    ACC_STATIC = 8;
    ACC_FINAL = 16;
    ACC_SYNCHRONIZED = 32;
    ACC_BRIDGE = 64;
    ACC_VARARGS = 128;
    ACC_NATIVE = 256;
    ACC_ABSTRACT = 1024;
    ACC_STRICT = 2048;
    ACC_SYNTHETIC = 4096;
    constructor() {
      this.classFactory = null, this.ClassFactory = xo, this.vm = null, this.api = null, this._initialized = false, this._apiError = null, this._wakeupHandler = null, this._pollListener = null, this._pendingMainOps = [], this._pendingVmOps = [], this._cachedIsAppProcess = null;
      try {
        this._tryInitialize();
      } catch (e2) {
      }
    }
    _tryInitialize() {
      if (this._initialized) return true;
      if (null !== this._apiError) throw this._apiError;
      let e2;
      try {
        e2 = Tn(), this.api = e2;
      } catch (e3) {
        throw this._apiError = e3, e3;
      }
      if (null === e2) return false;
      const t2 = new Q(e2);
      return this.vm = t2, oo = t2, xo._initialize(t2, e2), this.classFactory = new xo(), this._initialized = true, true;
    }
    _dispose() {
      if (null === this.api) return;
      const { vm: e2 } = this;
      e2.perform((e3) => {
        xo._disposeAll(e3), f.dispose(e3);
      }), Script.nextTick(() => {
        Q.dispose(e2);
      });
    }
    get available() {
      return this._tryInitialize();
    }
    get androidVersion() {
      return me();
    }
    synchronized(e2, t2) {
      const { $h: n2 = e2 } = e2;
      if (!(n2 instanceof NativePointer)) throw new Error("Java.synchronized: the first argument `obj` must be either a pointer or a Java instance");
      const r2 = this.vm.getEnv();
      o("VM::MonitorEnter", r2.monitorEnter(n2));
      try {
        t2();
      } finally {
        r2.monitorExit(n2);
      }
    }
    enumerateLoadedClasses(e2) {
      this._checkAvailable();
      const { flavor: t2 } = this.api;
      "jvm" === t2 ? this._enumerateLoadedClassesJvm(e2) : "art" === t2 ? this._enumerateLoadedClassesArt(e2) : this._enumerateLoadedClassesDalvik(e2);
    }
    enumerateLoadedClassesSync() {
      const e2 = [];
      return this.enumerateLoadedClasses({ onMatch(t2) {
        e2.push(t2);
      }, onComplete() {
      } }), e2;
    }
    enumerateClassLoaders(e2) {
      this._checkAvailable();
      const { flavor: t2 } = this.api;
      if ("jvm" === t2) this._enumerateClassLoadersJvm(e2);
      else {
        if ("art" !== t2) throw new Error("Enumerating class loaders is not supported on Dalvik");
        this._enumerateClassLoadersArt(e2);
      }
    }
    enumerateClassLoadersSync() {
      const e2 = [];
      return this.enumerateClassLoaders({ onMatch(t2) {
        e2.push(t2);
      }, onComplete() {
      } }), e2;
    }
    _enumerateLoadedClassesJvm(e2) {
      const { api: t2, vm: n2 } = this, { jvmti: r2 } = t2, o2 = n2.getEnv(), i2 = Memory.alloc(4), a2 = Memory.alloc(Xo);
      r2.getLoadedClasses(i2, a2);
      const s2 = i2.readS32(), l2 = a2.readPointer(), c2 = [];
      for (let e3 = 0; e3 !== s2; e3++) c2.push(l2.add(e3 * Xo).readPointer());
      r2.deallocate(l2);
      try {
        for (const t3 of c2) {
          const n3 = o2.getClassName(t3);
          e2.onMatch(n3, t3);
        }
        e2.onComplete();
      } finally {
        c2.forEach((e3) => {
          o2.deleteLocalRef(e3);
        });
      }
    }
    _enumerateClassLoadersJvm(e2) {
      this.choose("java.lang.ClassLoader", e2);
    }
    _enumerateLoadedClassesArt(e2) {
      const { vm: t2, api: n2 } = this, r2 = t2.getEnv(), o2 = n2["art::JavaVMExt::AddGlobalRef"], { vm: i2 } = n2;
      rt(t2, r2, (t3) => {
        const a2 = st((n3) => {
          const a3 = o2(i2, t3, n3);
          try {
            const t4 = r2.getClassName(a3);
            e2.onMatch(t4, a3);
          } finally {
            r2.deleteGlobalRef(a3);
          }
          return true;
        });
        n2["art::ClassLinker::VisitClasses"](n2.artClassLinker.address, a2);
      }), e2.onComplete();
    }
    _enumerateClassLoadersArt(e2) {
      const { classFactory: t2, vm: n2, api: r2 } = this, o2 = n2.getEnv(), i2 = r2["art::ClassLinker::VisitClassLoaders"];
      if (void 0 === i2) throw new Error("This API is only available on Android >= 7.0");
      const a2 = t2.use("java.lang.ClassLoader"), s2 = [], l2 = r2["art::JavaVMExt::AddGlobalRef"], { vm: c2 } = r2;
      rt(n2, o2, (e3) => {
        const t3 = ct((t4) => (s2.push(l2(c2, e3, t4)), true));
        it(() => {
          i2(r2.artClassLinker.address, t3);
        });
      });
      try {
        s2.forEach((n3) => {
          const r3 = t2.cast(n3, a2);
          e2.onMatch(r3);
        });
      } finally {
        s2.forEach((e3) => {
          o2.deleteGlobalRef(e3);
        });
      }
      e2.onComplete();
    }
    _enumerateLoadedClassesDalvik(e2) {
      const { api: t2 } = this, n2 = ptr("0xcbcacccd"), r2 = t2.gDvm.add(172).readPointer(), o2 = r2.readS32(), i2 = r2.add(12).readPointer(), a2 = 8 * o2;
      for (let t3 = 0; t3 < a2; t3 += 8) {
        const r3 = i2.add(t3).add(4).readPointer();
        if (r3.isNull() || r3.equals(n2)) continue;
        const o3 = r3.add(24).readPointer().readUtf8String();
        if (o3.startsWith("L")) {
          const t4 = o3.substring(1, o3.length - 1).replace(/\//g, ".");
          e2.onMatch(t4);
        }
      }
      e2.onComplete();
    }
    enumerateMethods(e2) {
      const { classFactory: t2 } = this, n2 = this.vm.getEnv(), r2 = t2.use("java.lang.ClassLoader");
      return zn.enumerateMethods(e2, this.api, n2).map((e3) => {
        const o2 = e3.loader;
        return e3.loader = null !== o2 ? t2.wrap(o2, r2, n2) : null, e3;
      });
    }
    scheduleOnMainThread(e2) {
      this.performNow(() => {
        this._pendingMainOps.push(e2);
        let { _wakeupHandler: t2 } = this;
        if (null === t2) {
          const { classFactory: e3 } = this, n2 = e3.use("android.os.Handler"), r2 = e3.use("android.os.Looper");
          t2 = n2.$new(r2.getMainLooper()), this._wakeupHandler = t2;
        }
        null === this._pollListener && (this._pollListener = Interceptor.attach(Process.getModuleByName("libc.so").getExportByName("epoll_wait"), this._makePollHook()), Interceptor.flush()), t2.sendEmptyMessage(1);
      });
    }
    _makePollHook() {
      const e2 = Process.id, { _pendingMainOps: t2 } = this;
      return function() {
        if (this.threadId !== e2) return;
        let n2;
        for (; void 0 !== (n2 = t2.shift()); ) try {
          n2();
        } catch (e3) {
          Script.nextTick(() => {
            throw e3;
          });
        }
      };
    }
    perform(e2) {
      if (this._checkAvailable(), this._isAppProcess() && null === this.classFactory.loader) this._pendingVmOps.push(e2), 1 === this._pendingVmOps.length && this._performPendingVmOpsWhenReady();
      else try {
        this.vm.perform(e2);
      } catch (e3) {
        Script.nextTick(() => {
          throw e3;
        });
      }
    }
    performNow(e2) {
      return this._checkAvailable(), this.vm.perform(() => {
        const { classFactory: t2 } = this;
        if (this._isAppProcess() && null === t2.loader) {
          const e3 = t2.use("android.app.ActivityThread").currentApplication();
          null !== e3 && Yo(t2, e3);
        }
        return e2();
      });
    }
    _performPendingVmOpsWhenReady() {
      this.vm.perform(() => {
        const { classFactory: e2 } = this, t2 = e2.use("android.app.ActivityThread"), n2 = t2.currentApplication();
        if (null !== n2) return Yo(e2, n2), void this._performPendingVmOps();
        const r2 = this;
        let o2 = false, i2 = "early";
        const a2 = t2.handleBindApplication;
        a2.implementation = function(t3) {
          if (null !== t3.instrumentationName.value) {
            i2 = "late";
            const t4 = e2.use("android.app.LoadedApk").makeApplication;
            t4.implementation = function(n3, i3) {
              return o2 || (o2 = true, ei(e2, this), r2._performPendingVmOps()), t4.apply(this, arguments);
            };
          }
          a2.apply(this, arguments);
        };
        const s2 = t2.getPackageInfo.overloads.map((e3) => [e3.argumentTypes.length, e3]).sort(([e3], [t3]) => t3 - e3).map(([e3, t3]) => t3)[0];
        s2.implementation = function(...t3) {
          const n3 = s2.call(this, ...t3);
          return o2 || "early" !== i2 || (o2 = true, ei(e2, n3), r2._performPendingVmOps()), n3;
        };
      });
    }
    _performPendingVmOps() {
      const { vm: e2, _pendingVmOps: t2 } = this;
      let n2;
      for (; void 0 !== (n2 = t2.shift()); ) try {
        e2.perform(n2);
      } catch (e3) {
        Script.nextTick(() => {
          throw e3;
        });
      }
    }
    use(e2, t2) {
      return this.classFactory.use(e2, t2);
    }
    openClassFile(e2) {
      return this.classFactory.openClassFile(e2);
    }
    choose(e2, t2) {
      this.classFactory.choose(e2, t2);
    }
    retain(e2) {
      return this.classFactory.retain(e2);
    }
    cast(e2, t2) {
      return this.classFactory.cast(e2, t2);
    }
    array(e2, t2) {
      return this.classFactory.array(e2, t2);
    }
    backtrace(e2) {
      return wt(this.vm, e2);
    }
    isMainThread() {
      const e2 = this.classFactory.use("android.os.Looper"), t2 = e2.getMainLooper(), n2 = e2.myLooper();
      return null !== n2 && t2.$isSameObject(n2);
    }
    registerClass(e2) {
      return this.classFactory.registerClass(e2);
    }
    deoptimizeEverything() {
      const { vm: e2 } = this;
      return Ot(e2, e2.getEnv());
    }
    deoptimizeBootImage() {
      const { vm: e2 } = this;
      return Ft(e2, e2.getEnv());
    }
    deoptimizeMethod(e2) {
      const { vm: t2 } = this;
      return Ut(t2, t2.getEnv(), e2);
    }
    _checkAvailable() {
      if (!this.available) throw new Error("Java API not available");
    }
    _isAppProcess() {
      let e2 = this._cachedIsAppProcess;
      if (null === e2) {
        if ("jvm" === this.api.flavor) return e2 = false, this._cachedIsAppProcess = e2, e2;
        const t2 = new NativeFunction(Module.getGlobalExportByName("readlink"), "pointer", ["pointer", "pointer", "pointer"], { exceptions: "propagate" }), n2 = Memory.allocUtf8String("/proc/self/exe"), r2 = 1024, o2 = Memory.alloc(r2), i2 = t2(n2, o2, ptr(r2)).toInt32();
        if (-1 !== i2) {
          const t3 = o2.readUtf8String(i2);
          e2 = /^\/system\/bin\/app_process/.test(t3);
        } else e2 = true;
        this._cachedIsAppProcess = e2;
      }
      return e2;
    }
  }();
  return Script.bindWeak(ti, () => {
    ti._dispose();
  }), ti;
}();
globalThis.Java = bridge;

// agent.ts
function emit(type, data) {
  try {
    send(JSON.stringify({ t: type, d: data, ts: Date.now() }));
  } catch (e) {
  }
}
function safeStr(obj) {
  if (obj === void 0 || obj === null)
    return "";
  try {
    return obj.toString();
  } catch (e) {
    try {
      return String(obj);
    } catch (e2) {
      return "<unprintable>";
    }
  }
}
function safeIntent(intent) {
  if (!intent)
    return "";
  try {
    const parts = [];
    const comp = intent.getComponent();
    if (comp)
      parts.push("cmp=" + safeStr(comp));
    const action = intent.getAction();
    if (action)
      parts.push("act=" + safeStr(action));
    const data = intent.getData();
    if (data)
      parts.push("data=" + safeStr(data));
    const extras = intent.getExtras();
    if (extras)
      parts.push("extras=" + safeStr(extras));
    return parts.join(" ");
  } catch (e) {
    return safeStr(intent);
  }
}
function hookAll(className, methodName, callback) {
  try {
    const cls = Java.use(className);
    const overloads = cls[methodName].overloads;
    overloads.forEach((overload) => {
      overload.implementation = function() {
        const ret = overload.apply(this, arguments);
        try {
          callback(ret, arguments, this);
        } catch (e) {
        }
        return ret;
      };
    });
  } catch (e) {
  }
}
function hookOne(overloadObj, callback) {
  try {
    overloadObj.implementation = function() {
      const ret = overloadObj.apply(this, arguments);
      try {
        callback(ret, arguments, this);
      } catch (e) {
      }
      return ret;
    };
  } catch (e) {
  }
}
function installJavaHooks() {
  Java.perform(() => {
    function tryHook(label, fn) {
      try {
        fn();
      } catch (e) {
        emit("frida_logs", {
          message: "Java hook section failed [" + label + "]: " + safeStr(e) + (e && e.stack ? " | " + e.stack : "")
        });
      }
    }
    tryHook("URL", () => {
      const URL = Java.use("java.net.URL");
      URL.$init.overloads.forEach((ovl) => {
        hookOne(ovl, (ret, args, thiz) => {
          emit("url", { url: safeStr(thiz), source: "java.net.URL.<init>" });
        });
      });
    });
    tryHook("HttpURLConnection", () => {
      Java.use("java.net.HttpURLConnection");
      hookAll("java.net.HttpURLConnection", "connect", (ret, args, thiz) => {
        try {
          emit("url", { url: safeStr(thiz.getURL()), source: "HttpURLConnection.connect" });
        } catch (e) {
        }
      });
      hookAll("java.net.HttpURLConnection", "getInputStream", (ret, args, thiz) => {
        try {
          emit("url", { url: safeStr(thiz.getURL()), source: "HttpURLConnection.getInputStream" });
        } catch (e) {
        }
      });
      hookAll("java.net.HttpURLConnection", "getOutputStream", (ret, args, thiz) => {
        try {
          emit("url", { url: safeStr(thiz.getURL()), source: "HttpURLConnection.getOutputStream" });
        } catch (e) {
        }
      });
    });
    tryHook("HttpsURLConnection", () => {
      Java.use("javax.net.ssl.HttpsURLConnection");
      hookAll("javax.net.ssl.HttpsURLConnection", "connect", (ret, args, thiz) => {
        try {
          emit("url", { url: safeStr(thiz.getURL()), source: "HttpsURLConnection.connect" });
        } catch (e) {
        }
      });
    });
    tryHook("TLS", () => {
      hookAll("javax.net.ssl.SSLContext", "init", (ret, args, thiz) => {
        let tm = "null";
        try {
          if (args[1] && args[1].$className)
            tm = args[1].$className;
        } catch (e) {
        }
        emit("tls", { test: "SSLContext.init TrustManager", result: tm });
      });
      hookAll("javax.net.ssl.HttpsURLConnection", "setSSLSocketFactory", (ret, args, thiz) => {
        let name = "null";
        try {
          name = args[0] ? args[0].$className : "null";
        } catch (e) {
        }
        emit("tls", { test: "HttpsURLConnection.setSSLSocketFactory", result: name });
      });
      hookAll("javax.net.ssl.HttpsURLConnection", "setHostnameVerifier", (ret, args, thiz) => {
        let name = "null";
        try {
          name = args[0] ? args[0].$className : "null";
        } catch (e) {
        }
        emit("tls", { test: "HttpsURLConnection.setHostnameVerifier", result: name });
      });
    });
    tryHook("Crypto", () => {
      hookAll("javax.crypto.Cipher", "getInstance", (ret, args, thiz) => {
        emit("apimon", { api: "Cipher.getInstance", detail: safeStr(args[0]) });
      });
      hookAll("javax.crypto.Cipher", "doFinal", (ret, args, thiz) => {
        try {
          const algo = thiz.getAlgorithm ? safeStr(thiz.getAlgorithm()) : "?";
          emit("apimon", { api: "Cipher.doFinal", detail: algo });
        } catch (e) {
        }
      });
      hookAll("java.security.MessageDigest", "getInstance", (ret, args, thiz) => {
        emit("apimon", { api: "MessageDigest.getInstance", detail: safeStr(args[0]) });
      });
      hookAll("java.security.SecureRandom", "$init", (ret, args, thiz) => {
        emit("apimon", { api: "SecureRandom.<init>", detail: "" });
      });
    });
    tryHook("Storage", () => {
      hookAll("android.content.Context", "getSharedPreferences", (ret, args, thiz) => {
        emit("file", { type: "shared_prefs", file: safeStr(args[0]) });
      });
      hookAll("android.content.SharedPreferences$Editor", "putString", (ret, args, thiz) => {
        emit("file", { type: "shared_prefs_write", file: safeStr(args[0]) });
      });
      hookAll("android.database.sqlite.SQLiteDatabase", "execSQL", (ret, args, thiz) => {
        emit("file", { type: "sqlite", file: safeStr(args[0]) });
      });
      hookAll("android.database.sqlite.SQLiteDatabase", "query", (ret, args, thiz) => {
        try {
          const table = args.length > 0 ? safeStr(args[0]) : "?";
          emit("file", { type: "sqlite", file: "query:" + table });
        } catch (e) {
        }
      });
    });
    tryHook("Activity IPC", () => {
      const Activity = Java.use("android.app.Activity");
      Activity.startActivity.overloads.forEach((ovl) => {
        hookOne(ovl, (ret, args, thiz) => {
          if (args.length > 0 && args[0] !== null) {
            emit("apimon", { api: "Activity.startActivity", detail: safeIntent(args[0]) });
          }
        });
      });
    });
  });
}
function parseIPv4MappedIPv6(addrPtr) {
  const bytes = [];
  for (let i = 0; i < 16; i++) {
    bytes.push(addrPtr.add(8 + i).readU8());
  }
  let isV4Mapped = true;
  for (let i = 0; i < 10; i++) {
    if (bytes[i] !== 0) {
      isV4Mapped = false;
      break;
    }
  }
  if (isV4Mapped && bytes[10] === 255 && bytes[11] === 255) {
    return bytes[12] + "." + bytes[13] + "." + bytes[14] + "." + bytes[15];
  }
  let isV4Compat = true;
  for (let i = 0; i < 12; i++) {
    if (bytes[i] !== 0) {
      isV4Compat = false;
      break;
    }
  }
  if (isV4Compat) {
    return bytes[12] + "." + bytes[13] + "." + bytes[14] + "." + bytes[15];
  }
  const parts = [];
  for (let i = 0; i < 16; i += 2) {
    const word = bytes[i] << 8 | bytes[i + 1];
    parts.push(word.toString(16));
  }
  return "[" + parts.join(":") + "]";
}
function isLoopbackOrZeroIp(ip) {
  if (!ip || ip === "0.0.0.0")
    return true;
  if (ip === "127.0.0.1")
    return true;
  if (ip === "[0000:0000:0000:0000:0000:0000:0000:0000]")
    return true;
  if (ip === "[0000:0000:0000:0000:0000:0000:0000:0001]")
    return true;
  return false;
}
function installNativeHooks() {
  try {
    const libc = Process.findModuleByName("libc.so");
    const connectAddr = libc ? libc.findExportByName("connect") : null;
    if (connectAddr) {
      Interceptor.attach(connectAddr, {
        onEnter(args) {
          try {
            const fd = args[0].toInt32();
            const family = args[1].readU16();
            if (family === 2) {
              const port = args[1].add(2).readU16().toString(16);
              const portNum = parseInt(port, 16);
              const ipBytes = [];
              for (let i = 0; i < 4; i++) {
                ipBytes.push(args[1].add(4 + i).readU8());
              }
              const ip = ipBytes.join(".");
              if (!isLoopbackOrZeroIp(ip)) {
                emit("native_net", { type: "connect", ip: ip + ":" + portNum });
              }
            } else if (family === 10) {
              const ip = parseIPv4MappedIPv6(args[1]);
              const port = args[1].add(2).readU16().toString(16);
              const portNum = parseInt(port, 16);
              if (!isLoopbackOrZeroIp(ip)) {
                emit("native_net", { type: "connect", ip: ip + ":" + portNum });
              }
            }
          } catch (e) {
          }
        }
      });
    }
  } catch (e) {
  }
}
function getDiagnostics() {
  return {
    platform: Process.platform,
    arch: Process.arch,
    pointerSize: Process.pointerSize,
    fridaVersion: Frida.version,
    pid: Process.id
  };
}
function main() {
  const diagnostics = getDiagnostics();
  emit("frida_logs", { message: "Hook loader started: " + JSON.stringify(diagnostics) });
  try {
    const javaType = typeof Java;
    const javaKeys = Object.getOwnPropertyNames(Java).join(",");
    const javaProtoKeys = Java && Java.prototype ? Object.getOwnPropertyNames(Java.prototype).join(",") : "none";
    emit("frida_logs", {
      message: `Java bridge import: type=${javaType}, keys=[${javaKeys}], proto=[${javaProtoKeys}]`
    });
  } catch (e) {
    emit("frida_logs", { message: "Java bridge import inspection failed: " + safeStr(e) });
  }
  let javaAvailable = null;
  let javaError = null;
  try {
    javaAvailable = Java.available;
  } catch (e) {
    javaError = safeStr(e) + (e && e.stack ? " | " + e.stack : "");
    javaAvailable = false;
  }
  diagnostics.javaAvailable = javaAvailable;
  diagnostics.javaError = javaError;
  emit("java_status", diagnostics);
  if (javaAvailable) {
    try {
      installJavaHooks();
    } catch (e) {
      emit("frida_logs", { message: "Java hook installation failed: " + safeStr(e) });
    }
  } else {
    emit("frida_logs", {
      message: "Java bridge unavailable on " + diagnostics.arch + " (" + (javaError || "Java.available is false") + "); falling back to native hooks."
    });
  }
  try {
    installNativeHooks();
  } catch (e) {
    emit("frida_logs", { message: "Native hook installation failed: " + safeStr(e) });
  }
  emit("frida_logs", { message: "Standalone dynamic hooks loaded (Java=" + javaAvailable + ")" });
}
main();

✄
{
  "version": 3,
  "sources": ["bridge.js", "agent.ts"],
  "mappings": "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;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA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AA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AAAA;AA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",
  "names": ["t", "n", "r", "o", "e", "i", "a", "s", "l", "c", "d", "u", "h", "p", "f", "_", "m", "g", "b", "y", "v", "w", "E", "S", "N", "L", "k", "C", "j", "M", "I", "R", "P", "A", "x", "T", "U", "O", "F", "D", "z", "V", "$"]
}
